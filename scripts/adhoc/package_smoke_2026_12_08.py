#!/usr/bin/env python3
"""Installed beta acceptance, authored 2026-12-08; never run native tools.

Inputs: a fresh installed Python environment, --source-root to exclude, optional
complete external T05 evidence plus its manifest hash, optional portable START
and failed-attempt evidence directories, and optional --agent.
Run with that environment's `python -I` from outside the source checkout.
Outputs: fresh --output-dir containing CLI/API reports, stdout/stderr, protocol
and resource receipts or failure.json. This helper never builds or installs.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import asyncio
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import traceback


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def inventory(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def stable(value):
    if isinstance(value, dict):
        return {k: stable(v) for k, v in value.items() if k != "generated_at"}
    if isinstance(value, list):
        return [stable(v) for v in value]
    return value


def save(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def command(output, label, argv, environment, expected=0):
    result = subprocess.run(argv, env=environment, cwd=output, capture_output=True,
                            text=True, timeout=90)
    (output / (label + ".stdout")).write_text(result.stdout, encoding="utf-8")
    (output / (label + ".stderr")).write_text(result.stderr, encoding="utf-8")
    require(result.returncode == expected, f"{label}: status {result.returncode}, expected {expected}: {result.stderr}")
    return result


EXPECTED_HOLDS = {
    "development_frozen": False, "held_out_enrolled": False,
    "frozen_result_free": False, "execution_authorized": False,
    "outcomes_included": False, "selected_identifier": None,
    "actual_outcomes": [], "pass_criterion_bindings": [], "refmac_followup": "held",
}
START_MANIFEST = "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979"
FAILED_MANIFEST = "221c3e0249b8b2fa14c04f7a83eccea69a1916006e699b54d2f6b06d95f3afd2"
START_SUBJECT = "pdb:sha256:6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"


def check_nonregular_inputs(output, cli, environment, pair_path, only=None):
    """Check six owned FIFO cases in bounded children, never in this process."""
    scenarios = ("t05", "pair-manifest", "start", "final", "dataset", "context")
    require(only is None or only in scenarios, "unknown nonregular-input case")
    failures = []
    api_code = (
        "import json, sys\n"
        "from pathlib import Path\n"
        "from protstruct_review.api import assess_manifest, assess_pair, replay_t05\n"
        "path = Path(sys.argv[2])\n"
        "try:\n"
        "    if sys.argv[1] == 't05':\n"
        "        replay_t05(path, manifest_sha256=sys.argv[3])\n"
        "    elif sys.argv[1] == 'manifest':\n"
        "        assess_manifest(path)\n"
        "    else:\n"
        "        assess_pair(json.loads(path.read_text()), base_dir=path.parent)\n"
        "except ValueError as exc:\n"
        "    print(json.dumps({'error': str(exc)}))\n"
        "    raise SystemExit(2)\n"
        "raise SystemExit('FIFO input unexpectedly accepted')\n"
    )
    for scenario in ((only,) if only is not None else scenarios):
        case = output / f"nonregular-{scenario}"
        case.mkdir()
        fifo = case / ("manifest.json" if scenario in ("t05", "pair-manifest") else "input.fifo")
        outcomes = []
        if scenario == "t05":
            expected_error = "T05 manifest must be a regular file"
            accepted_output = case / "accepted.json"
            commands = (
                ("api", [sys.executable, "-I", "-c", api_code, "t05", str(case), START_MANIFEST]),
                ("cli", [str(cli), "replay-t05", str(case), "--manifest-sha256", START_MANIFEST,
                         "--output-file", str(accepted_output)]),
            )
        else:
            expected_error = ("Pair manifest must be a regular file" if scenario == "pair-manifest"
                              else "Pair input must be a regular file")
            manifest = fifo
            if scenario != "pair-manifest":
                document = json.loads(pair_path.read_text())
                for role in ("start", "final"):
                    document[role]["path"] = str(pair_path.parent / document[role]["path"])
                if scenario in ("start", "final"):
                    document[scenario]["path"] = str(fifo)
                elif scenario == "dataset":
                    document["datasets"] = [{"path": str(fifo), "sha256": "0" * 64,
                                             "subject_ref": "data:sha256:" + "0" * 64,
                                             "description": "owned nonregular input"}]
                else:
                    document["supplied_evidence"] = [{"path": str(fifo), "sha256": "0" * 64,
                                                      "subject_ref": document["start"]["subject_ref"],
                                                      "description": "owned nonregular context"}]
                manifest = case / "pair-manifest.json"
                save(manifest, document)
            accepted_output = case / "cli-output" / "assessment.json"
            commands = [("api-manifest", [sys.executable, "-I", "-c", api_code,
                                          "manifest", str(manifest)])]
            if scenario != "pair-manifest":
                commands.append(("api-dict", [sys.executable, "-I", "-c", api_code,
                                               "dict", str(manifest)]))
            commands.append(("cli", [str(cli), "pair", str(manifest),
                                      "--output-dir", str(accepted_output.parent)]))
        save(case / "invocations.json", {
            "scenario": scenario, "fixture_path": str(fifo), "fixture_type": "owned_FIFO",
            "commands": {label: argv for label, argv in commands},
            "timeout_seconds": 10, "expected_error": expected_error,
        })
        os.mkfifo(fifo, mode=0o600)
        try:
            for label, argv in commands:
                try:
                    result = subprocess.run(argv, cwd=output, env=environment,
                                            capture_output=True, text=True, timeout=10)
                except subprocess.TimeoutExpired as exc:
                    stdout = exc.stdout or ""
                    stderr = exc.stderr or ""
                    if isinstance(stdout, bytes):
                        stdout = stdout.decode("utf-8", errors="replace")
                    if isinstance(stderr, bytes):
                        stderr = stderr.decode("utf-8", errors="replace")
                    (case / f"{label}.stdout").write_text(stdout, encoding="utf-8")
                    (case / f"{label}.stderr").write_text(stderr, encoding="utf-8")
                    outcomes.append({"route": label, "timed_out": True, "returncode": None})
                    failures.append(f"{scenario}/{label} blocked on the FIFO")
                    continue
                (case / f"{label}.stdout").write_text(result.stdout, encoding="utf-8")
                (case / f"{label}.stderr").write_text(result.stderr, encoding="utf-8")
                outcomes.append({"route": label, "timed_out": False, "returncode": result.returncode})
                if result.returncode != 2 or expected_error not in result.stdout + result.stderr:
                    failures.append(f"{scenario}/{label} lacked the specific exit-2 refusal")
                if label.startswith("api"):
                    try:
                        refusal = json.loads(result.stdout)
                    except json.JSONDecodeError:
                        refusal = None
                    if refusal != {"error": expected_error}:
                        failures.append(f"{scenario}/{label} did not raise the expected ValueError")
                elif scenario != "t05":
                    failure_path = accepted_output.parent / "failure.json"
                    if failure_path.is_file():
                        failure = json.loads(failure_path.read_text())
                        if failure.get("status") != "refused" or expected_error not in json.dumps(failure):
                            failures.append(f"{scenario}/cli failure receipt did not preserve the refusal")
                    else:
                        failures.append(f"{scenario}/cli did not retain failure.json")
                    if scenario == "pair-manifest" and (accepted_output.parent / "manifest.input.json").exists():
                        failures.append("FIFO pair manifest was retained as an admitted manifest")
                if accepted_output.exists():
                    failures.append(f"{scenario}/{label} created an accepted result")
        finally:
            removed = fifo.is_fifo() and not fifo.is_symlink()
            if removed:
                fifo.unlink()
            else:
                failures.append(f"{scenario} owned FIFO disappeared or changed type")
            save(case / "outcomes.json", {"commands": outcomes, "owned_fifo_removed": removed})
    require(not failures, "Nonregular-input refusals failed: " + "; ".join(failures))


def check_replay_refusals(output, cli, environment, root, digest, replay_t05):
    """Exercise admission against real coherent inputs, preserving the original."""
    changed = output / "changed-manifest-evidence"
    shutil.copytree(root, changed)
    manifest = changed / "manifest.json"
    # JSON content remains valid and every artifact remains present. Only the
    # original manifest-byte digest is changed, so refusal must name that guard.
    original_manifest = manifest.read_bytes()
    manifest.chmod(manifest.stat().st_mode | 0o200)
    manifest.write_bytes(original_manifest + b"\n")
    require(json.loads(manifest.read_bytes()) == json.loads(original_manifest), "changed-manifest fixture lost coherent JSON content")
    cases = (
        ("unsupported-digest", root, "0" * 64, "unsupported T05 manifest digest"),
        ("changed-manifest", changed, digest, "T05 manifest bytes differ from the supplied sha256"),
    )
    refusals = {}
    for label, evidence, supplied_digest, guard in cases:
        try:
            replay_t05(evidence, manifest_sha256=supplied_digest)
        except ValueError as error:
            require(guard in str(error), f"{label}: API failed at an unintended guard: {error}")
            api_refusal = {"error_type": type(error).__name__, "reason": str(error)}
        else:
            raise AssertionError(f"{label}: API accepted invalid replay admission")
        accepted_output = output / (label + "-accepted.json")
        result = command(output, "refuse-" + label,
                         [str(cli), "replay-t05", str(evidence), "--manifest-sha256", supplied_digest,
                          "--output-file", str(accepted_output)], environment, 2)
        cli_refusal = json.loads(result.stdout)
        require(cli_refusal.get("status") == "refused" and cli_refusal.get("error_type") == "ValueError"
                and guard in cli_refusal.get("reason", ""), f"{label}: CLI failed at an unintended guard")
        require(not accepted_output.exists(), f"{label}: CLI retained an accepted report")
        refusals[label] = {"expected_guard": guard, "supplied_manifest_sha256": supplied_digest,
                           "actual_manifest_sha256": hashlib.sha256((evidence / "manifest.json").read_bytes()).hexdigest(),
                           "api": api_refusal, "cli": cli_refusal, "accepted_output_exists": False}
    save(output / "replay-refusals.json", refusals)


def check_native_jobs(output, cli, environment, package, start_root, failed_root,
                      report_retained_job, replay_t05):
    """Check installed real-job assembly and the successful failed-replay return."""
    for label, evidence, digest, count, reason, state, parent_state in (
        ("attempt04", start_root, START_MANIFEST, 106, "validation_only", "complete", "complete"),
        ("attempt01", failed_root, FAILED_MANIFEST, 32, "failed_job_no_admitted_final", "not_started", "failed"),
    ):
        evidence = evidence.resolve()
        original = inventory(evidence)
        raw = (evidence / "manifest.json").read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, f"{label}: supplied portable evidence identity differs")
        source = json.loads(raw)
        descriptor = {
            "schema_version": "1", "import_id": "installed-" + label,
            "source_kind": "onesar_t05_capture_v1", "evidence_root": str(evidence),
            "source_manifest": {"path": "manifest.json", "sha256": digest, "bytes": len(raw)},
            "job_ref": "retained:sha256:" + digest + "#phenix-stock",
            "subject_ref": START_SUBJECT, "pair_manifest": None, "pair_unavailable_reason": reason,
        }
        descriptor_path = output / ("native-" + label + "-descriptor.json")
        save(descriptor_path, descriptor)
        report = report_retained_job(descriptor_path)
        require(report["source_manifest"] == descriptor["source_manifest"], "native report source manifest changed")
        require(report["descriptor_sha256"] == hashlib.sha256(descriptor_path.read_bytes()).hexdigest(),
                "native report descriptor identity differs")
        job = report["job"]
        require(job["job_ref"] == descriptor["job_ref"] and job["source_kind"] == "onesar_t05_capture_v1"
                and job["synthetic"] is False, "native job identity/source changed")
        require(job["kind"] == "validation_preparation" and job["state"] == state
                and job["parent_diagnostic_state"] == parent_state, "native job classification changed")
        require(job["failure"] == source.get("failure"), "native job failure context was not preserved")
        require(report["pair_assessment"] is None and report["pair_manifest"] is None
                and report["coverage"]["pair"] == "unavailable"
                and report["coverage"]["pair_unavailable_reason"] == reason, "native diagnostic acquired a refinement pair")
        require(report["assessment_verdict_status"] == "informational" and not report["pass_criterion_bindings"],
                "native job promoted a verdict")
        require(report["scientific_holds"] == source["scientific_holds"] == EXPECTED_HOLDS,
                "native job changed scientific holds")
        verification = report["retained_evidence_verification"]
        replay_status = "retained_instrumented_diagnostic_replayed" if label == "attempt04" else "retained_failed_diagnostic"
        require(verification["source_manifest"] == descriptor["source_manifest"]
                and verification["artifacts_verified"] == count
                and verification["complete"] is (label == "attempt04")
                and verification["status"] == replay_status
                and verification["scientific_holds"] == EXPECTED_HOLDS
                and verification["independent_scientific_validation"] is False, "native evidence verification changed")
        implementation = package / "_internal" / "onesar_t05_diagnostic.py"
        require(verification["replay_implementation_sha256"] == hashlib.sha256(implementation.read_bytes()).hexdigest(),
                "native replay implementation pin differs from installed bytes")
        submitted, *remaining = report["models"]
        require(submitted["role"] == "input" and submitted["subject_ref"] == START_SUBJECT
                and submitted["sha256"] == source["artifacts"]["original.pdb"]["sha256"], "native input model identity differs")
        if label == "attempt04":
            require([row["role"] for row in remaining] == ["prepared_intermediate"], "prepared model became a refinement final")
            require(remaining[0]["sha256"] == source["artifacts"]["phenix-stock/prepared.pdb"]["sha256"],
                    "prepared model identity differs")
            require(report["job_reported_results"] and all(row["status"] == "native_reported_not_independent_measurement"
                    for row in report["job_reported_results"]), "native-reported results were promoted or lost")
        else:
            require(not remaining and not report["job_reported_results"], "pre-PHENIX failure gained native results")
            require(job["failure_scope"] == "parent_diagnostic_before_phenix_launch", "pre-PHENIX failure scope changed")
            replay = replay_t05(evidence, manifest_sha256=digest)
            require(replay["complete"] is False and replay["status"] == "retained_failed_diagnostic"
                    and replay["artifacts_verified"] == 32, "failed replay did not preserve its successful failure-report return")
            require(replay["failure"] == source["failure"] and replay["scientific_holds"] == EXPECTED_HOLDS
                    and replay["assessment_verdict_status"] == "informational" and not replay["pass_criterion_bindings"],
                    "failed replay changed evidence or promoted a verdict")
            save(output / "api-t05-failed.json", replay)
            command(output, "t05-failed", [str(cli), "replay-t05", str(evidence), "--manifest-sha256", digest,
                    "--output-file", str(output / "cli-t05-failed.json")], environment)
            require(json.loads((output / "cli-t05-failed.json").read_text()) == replay, "CLI/API failed replay differs")
        save(output / ("api-native-" + label + ".json"), report)
        persisted = output / ("cli-native-" + label + ".json")
        command(output, "native-job-" + label, [str(cli), "job", str(descriptor_path),
                "--output-file", str(persisted)], environment)
        require(stable(json.loads(persisted.read_text())) == stable(report), "CLI/API native-job content differs")
        require(inventory(evidence) == original, "portable native evidence changed")


async def check_agent(output, launcher, examples, environment, expected_reports):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters, get_default_environment

    startup = output / "startup-bytecode"
    application = output / "application-bytecode"
    startup.mkdir()
    application.mkdir()
    # Compare the installed launch against interpreter startup, without -B or
    # PYTHONDONTWRITEBYTECODE. This detects entry-module/package/SDK bytecode.
    baseline_env = get_default_environment() | environment | {"PYTHONPYCACHEPREFIX": str(startup)}
    command(output, "mcp-startup", [sys.executable, "-c", "pass"], baseline_env)
    broken = output / "broken-descriptor.json"
    broken.write_text("{}\n", encoding="utf-8")
    parameters = StdioServerParameters(
        command=str(launcher),
        args=["--job", "success", examples["owned_success"], "--job", "failed",
              examples["owned_failed"], "--job", "broken", str(broken)],
        cwd=output,
        env=environment | {"PYTHONPYCACHEPREFIX": str(application)},
    )
    observed = {}
    async with Client(parameters, read_timeout_seconds=30) as client:
        listing = await client.list_tools()
        require([tool.name for tool in listing.tools] == ["retained_job_report"], "unexpected MCP tools")
        tool, = listing.tools
        require(tool.annotations.read_only_hint and not tool.annotations.open_world_hint, "MCP annotations changed")
        require(set(tool.input_schema["properties"]) == {"job_id"}, "MCP accepted a path argument")
        for name, expected in expected_reports.items():
            result = await client.call_tool("retained_job_report", {"job_id": name})
            require(not result.is_error, f"MCP report failed: {name}")
            require(stable(result.structured_content) == stable(expected), "MCP/API content differs")
            observed[name] = result.structured_content
        for name in ("unknown", "../outside", str(broken), "broken"):
            result = await client.call_tool("retained_job_report", {"job_id": name})
            require(result.is_error, "MCP admitted an unknown ID or broken descriptor")
        override = await client.call_tool("retained_job_report", {
            "job_id": "success", "descriptor_path": examples["owned_failed"],
        })
        require(not override.is_error and stable(override.structured_content) == stable(expected_reports["success"]),
                "MCP extra path argument changed the launch binding")
    startup_files = inventory(startup)
    unexpected = {path: digest for path, digest in inventory(application).items()
                  if startup_files.get(path) != digest}
    require(not unexpected, f"installed MCP launch wrote application bytecode: {list(unexpected)[:8]}")
    save(output / "mcp-reports.json", observed)
    save(output / "mcp-bytecode-receipt.json", {"interpreter_startup": startup_files,
                                               "application_cache": inventory(application),
                                               "non_startup_writes": unexpected})


def run(args, output):
    import protstruct_review
    from protstruct_review.api import assess_manifest, assess_pair, copy_examples, replay_t05, report_retained_job

    source = args.source_root.resolve()
    package = Path(protstruct_review.__file__).resolve().parent
    require(not package.is_relative_to(source), "package imported from source checkout")
    require(not Path.cwd().resolve().is_relative_to(source), "acceptance cwd is inside source checkout")
    require(sys.flags.isolated == 1, "run the acceptance helper with python -I")
    require(not os.environ.get("PYTHONPATH"), "clear PYTHONPATH before installed acceptance")
    require(importlib.metadata.version("protstruct-review") == protstruct_review.__version__, "metadata/version mismatch")
    for name in ("gemmi", "biotite"):
        require(importlib.util.find_spec(name) is None, f"base environment unexpectedly has {name}")
    require((importlib.util.find_spec("mcp") is not None) == args.agent, "MCP presence differs from selected acceptance mode")
    binary_dir = Path(sys.executable).parent
    cli = binary_dir / "protstruct-review"
    launcher = binary_dir / "protstruct-review-mcp"
    require(cli.is_file() and launcher.is_file(), "installed entry points missing")
    resources_before = {name: inventory(package / name) for name in ("examples", "resources")}
    for name in resources_before:
        for path in [*(package / name).rglob("*"), package / name]:
            path.chmod(path.stat().st_mode & ~0o222)
    environment = {key: value for key, value in os.environ.items()
                   if key not in {"PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"}}
    environment.update(PATH=str(output / "unavailable-native-bin"), PYTHONNOUSERSITE="1",
                       PROTSTRUCT_PHENIX_BIN=str(output / "unavailable-phenix"),
                       PROTSTRUCT_CCP4_SETUP=str(output / "unavailable-ccp4"),
                       PROTSTRUCT_PROBE=str(output / "unavailable-probe"),
                       PROTSTRUCT_REDUCE=str(output / "unavailable-reduce"))
    examples = copy_examples(output / "api-examples")
    command(output, "examples", [str(cli), "examples", str(output / "cli-examples")], environment)
    require(inventory(output / "api-examples") == inventory(output / "cli-examples"), "CLI/API resource copies differ")
    source_before = inventory(output / "api-examples")
    pair_path = Path(examples["pair"])
    if args.nonregular_only:
        check_nonregular_inputs(output, cli, environment, pair_path, only=args.nonregular_only)
        require(inventory(output / "api-examples") == source_before, "refusal checks changed owned examples")
        save(output / "nonregular-acceptance.json", {
            "status": "passed", "scenario": args.nonregular_only,
            "scope": "bounded installed API/CLI refusal only; not full package acceptance",
        })
        return
    pair = assess_manifest(pair_path)
    from_dict = assess_pair(json.loads(pair_path.read_text()), base_dir=pair_path.parent)
    require(stable({k: v for k, v in pair.items() if k != "manifest_sha256"}) == stable(from_dict), "dict/file pair APIs differ")
    change = pair["observations"]["change_relative_to_input"]
    require(change["shared_all_heavy_atoms"]["atom_count"] == 5, "owned pair heavy population changed")
    require(change["shared_all_heavy_atoms"]["unsuperposed_rmsd_angstrom"] == 0.2236, "owned pair arithmetic changed")
    require(change["shared_ca_atoms"]["atom_count"] == 4, "owned pair CA population changed")
    require(change["shared_ca_atoms"]["unsuperposed_rmsd_angstrom"] == 0.25, "owned CA arithmetic changed")
    require(len(pair["selection_identity"]["added_keys"]) == 1 and not pair["selection_identity"]["removed_keys"],
            "owned pair inventory changed")
    require(pair["assessment_verdict_status"] == "informational" and not pair["pass_criterion_bindings"], "pair promoted a verdict")
    save(output / "api-pair.json", pair)
    command(output, "pair", [str(cli), "pair", str(pair_path), "--output-dir", str(output / "cli-pair")], environment)
    require(stable(json.loads((output / "cli-pair/assessment.json").read_text())) == stable(pair), "CLI/API pair differs")
    command(output, "refuse-existing-pair", [str(cli), "pair", str(pair_path), "--output-dir", str(output / "cli-pair")], environment, 2)
    command(output, "refuse-missing-pair", [str(cli), "pair", str(output / "missing.json"), "--output-dir", str(output / "failed-pair")], environment, 2)
    require(json.loads((output / "failed-pair/failure.json").read_text())["status"] == "refused", "pair failure was not retained")
    reports = {}
    for name, key in (("success", "owned_success"), ("failed", "owned_failed")):
        report = report_retained_job(Path(examples[key]))
        require(report["assessment_verdict_status"] == "informational" and not report["pass_criterion_bindings"], "job promoted a verdict")
        save(output / ("api-" + name + ".json"), report)
        command(output, "job-" + name, [str(cli), "job", examples[key], "--output-file", str(output / ("cli-" + name + ".json"))], environment)
        require(stable(json.loads((output / ("cli-" + name + ".json")).read_text())) == stable(report), "CLI/API job differs")
        reports[name] = report
    require(reports["success"]["job_reported_results"][0]["value"] == 999, "fabricated claim disappeared")
    require(reports["success"]["job_reported_results"][0]["status"] == "fabricated_owned_fixture_claim", "claim was promoted")
    require(reports["failed"]["pair_assessment"] is None, "failed job acquired a final pair")
    check_nonregular_inputs(output, cli, environment, pair_path)
    if args.t05_evidence:
        # A copied/moved evidence directory must include the exact full inventory.
        evidence_before = inventory(args.t05_evidence)
        replay = replay_t05(args.t05_evidence, manifest_sha256=args.manifest_sha256)
        require(replay["complete"] and replay["status"] == "retained_instrumented_diagnostic_replayed", "T05 did not replay")
        require(replay["scientific_holds"] == EXPECTED_HOLDS, "T05 scientific holds changed")
        save(output / "api-t05.json", replay)
        command(output, "t05", [str(cli), "replay-t05", str(args.t05_evidence), "--manifest-sha256", args.manifest_sha256,
                                 "--output-file", str(output / "cli-t05.json")], environment)
        require(json.loads((output / "cli-t05.json").read_text()) == replay, "CLI/API T05 differs")
        check_replay_refusals(output, cli, environment, args.t05_evidence, args.manifest_sha256, replay_t05)
        require(inventory(args.t05_evidence) == evidence_before, "external replay evidence changed")
    if args.t05_start_evidence:
        check_native_jobs(output, cli, environment, package, args.t05_start_evidence, args.t05_failed_evidence,
                          report_retained_job, replay_t05)
    if args.agent:
        asyncio.run(check_agent(output, launcher, examples, environment, reports))
    else:
        missing = command(output, "missing-agent", [str(launcher), "--job", "owned", examples["owned_success"]], environment, 2)
        require("MCP SDK missing" in missing.stderr and not missing.stdout, "missing SDK diagnostic is not explicit")
    require(inventory(output / "api-examples") == source_before, "owned evidence was modified")
    require({name: inventory(package / name) for name in resources_before} == resources_before, "installed resources changed")
    save(output / "acceptance.json", {"status": "passed", "python": sys.version,
                                     "package": str(package), "version": protstruct_review.__version__,
                                     "agent": args.agent, "external_t05_replayed": bool(args.t05_evidence),
                                     "replay_refusal_guards_checked": bool(args.t05_evidence),
                                     "nonregular_manifest_guard_checked": True,
                                     "nonregular_pair_guards_checked": True,
                                     "native_jobs_checked": bool(args.t05_start_evidence),
                                     "failed_t05_replayed": bool(args.t05_failed_evidence),
                                     "resources": resources_before})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--agent", action="store_true")
    parser.add_argument("--t05-evidence", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--t05-start-evidence", type=Path, help="Portable attempt04 root; explicit, no source-tree fallback")
    parser.add_argument("--t05-failed-evidence", type=Path, help="Portable attempt01 root; use with --t05-start-evidence")
    parser.add_argument("--nonregular-only", choices=("t05", "pair-manifest", "start", "final", "dataset", "context"),
                        help="Run one bounded installed refusal case only; not full package acceptance")
    args = parser.parse_args()
    if bool(args.t05_evidence) != bool(args.manifest_sha256):
        parser.error("--t05-evidence and --manifest-sha256 must be supplied together")
    if bool(args.t05_start_evidence) != bool(args.t05_failed_evidence):
        parser.error("--t05-start-evidence and --t05-failed-evidence must be supplied together")
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    try:
        run(args, output)
    except Exception as error:
        save(output / "failure.json", {"type": type(error).__name__, "reason": str(error),
                                      "traceback": traceback.format_exc()})
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
