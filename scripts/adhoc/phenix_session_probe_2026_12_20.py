"""Probe the installed PHENIX session API for the reporting pilot, 2026-12-20.

Read the configured installation through toolchain. Retain build and module
identity with the local pilot evidence. No provider, planner or refinement call.
"""
import argparse
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import toolchain  # noqa: E402


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def stable(report):
    """Only the two reporter timestamps can differ across invocations."""
    report = dict(report)
    report.pop("generated_at")
    if report["pair_assessment"] is not None:
        report["pair_assessment"] = dict(report["pair_assessment"])
        report["pair_assessment"].pop("generated_at")
    return json.dumps(report, sort_keys=True, allow_nan=False).encode()


def facts(report, descriptor):
    request = json.loads(descriptor.read_bytes())
    if (report["descriptor_sha256"] != digest(descriptor)
            or report["import_id"] != request["import_id"]
            or report["assessment_verdict_status"] != "informational"
            or report["pass_criterion_bindings"]
            or report["coverage"]["quality_or_improvement_verdict"]
            != "unavailable_no_criterion_evaluated"):
        raise ValueError("Identity or authority mismatch")
    pair = report["pair_assessment"]
    if request["source_kind"] == "phenix_refine_capture_v1":
        if (report["coverage"]["pair"] != "available" or pair is None
                or report["job_ref"] != request["job_ref"]
                or report["subject_ref"] != request["subject_ref"]
                or report["capture_report"]["complete"] is not True
                or pair["manifest_sha256"] != request["pair_manifest"]["sha256"]
                or pair["assessment_verdict_status"] != "informational"
                or pair["pass_criterion_bindings"]):
            raise ValueError("Missing or mismatched retained capture")
    elif (request["source_kind"] != "owned_synthetic_v1" or pair is not None
          or report["job"]["job_ref"] != request["job_ref"]
          or report["job"]["state"] != "failed"
          or report["coverage"]["pair"] != "unavailable"
          or report["coverage"]["pair_unavailable_reason"] != "failed_job_no_admitted_final"):
        raise ValueError("Expected the failed example without a pair")
    return {
        "source_kind": request["source_kind"],
        "descriptor_sha256": digest(descriptor),
        "import_id": report["import_id"],
        "job_ref": request["job_ref"],
        "coverage": report["coverage"],
        "verdict": report["assessment_verdict_status"],
        "pair_manifest_sha256": pair["manifest_sha256"] if pair else None,
        "report_without_timestamps_sha256": sha256(stable(report)).hexdigest(),
    }


def exchange(session_class, cli, descriptor, baseline):
    argv = [cli, "job", descriptor, "--output-file", "report.json"]
    session = session_class(session_dir="session")
    if session.get_num_cycles():
        raise ValueError("Use a fresh reporting session")
    session.record_decision(1, program="protstruct-review",
                            decision="Import retained evidence for reporting",
                            command=f"protstruct-review job {descriptor} --output-file report.json")
    run = toolchain.run_capture(argv, cwd=Path.cwd(), timeout=60,
                                env={key: os.environ[key] for key in ("HOME", "PATH")})
    Path("cli.stderr").write_text(run.stderr)
    run.check_returncode()
    report = json.loads(Path("report.json").read_bytes())
    if stable(report) != stable(json.loads(baseline.read_bytes())):
        raise ValueError("Session invocation disagrees with direct CLI")
    payload = facts(report, descriptor)
    session.record_result(1, json.dumps(payload, sort_keys=True))
    reopened = session_class(session_dir="session")
    history = reopened.get_history_for_agent()
    if (len(history) != 1 or history[0]["program"] != "protstruct-review"
            or json.loads(history[0]["summary"].partition("\nResult: ")[2]) != payload
            or json.loads(reopened.get_cycle(1)["result"]) != payload):
        raise ValueError("Session round trip failed")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--dependencies", type=Path)
    parser.add_argument("--exchange", nargs=3, type=Path, metavar=("CLI", "DESCRIPTOR", "BASELINE"))
    args = parser.parse_args()
    if args.exchange and not args.dependencies:
        parser.error("Exchange requires the private session dependencies")
    args.output.mkdir()
    evidence = toolchain.phenix_build_evidence()
    (args.output / "build.json").write_text(json.dumps(evidence, indent=2) + "\n")
    if evidence.get("parsed_build") != toolchain.PHENIX_VERSION:
        raise ValueError("Unverified host version")
    cmd = [toolchain.phenix("phenix.python"), "-B", str(Path(__file__).resolve()), "--worker"]
    if args.dependencies:
        cmd.append(args.dependencies.resolve(strict=True))
    if args.exchange:
        cmd.extend(p.resolve(strict=True) for p in args.exchange)
    run = toolchain.run_capture(cmd, cwd=args.output, timeout=60)
    (args.output / "stdout.txt").write_text(run.stdout)
    (args.output / "stderr.txt").write_text(run.stderr)
    run.check_returncode()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        if len(sys.argv) >= 3:
            sys.path.insert(0, sys.argv[2])
        from libtbx.langchain.agent import AgentSession
        if len(sys.argv) == 6:
            from importlib.metadata import version

            source = Path(inspect.getfile(AgentSession)).resolve()
            prefix = Path(sys.prefix).resolve()
            if (not source.is_relative_to(prefix)
                    or digest(source) != "e6406a943742935fc38aba321df76b7edd1bfd7b7607a641e6921510440bf62c"):
                raise ValueError("Unknown session implementation")
            receipt = {
                "host_build": toolchain.PHENIX_VERSION,
                "session_source_sha256": digest(source),
                "langchain_core": version("langchain-core"),
                "reloaded_history": exchange(AgentSession, *map(Path, sys.argv[3:])),
            }
            Path("receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        print(AgentSession.__module__)
    else:
        main()
