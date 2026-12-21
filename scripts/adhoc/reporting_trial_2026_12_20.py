"""Summarize the local v0.1.0b1 trial, 2026-12-20.

Inputs are an isolated beta directory and two PHENIX session directories.
Print the shareable subset of evidence without host paths or vendor records.
"""
import json
from pathlib import Path
import sys

from phenix_session_probe_2026_12_20 import digest, facts, stable, ROOT


def read(path):
    return json.loads(path.read_bytes())


def collect(root):
    beta = root / "beta"
    host = root / "host"
    receipt = {
        "mode": "automated_walkthrough",
        "wheel_sha256": digest(beta / "protstruct_review-0.1.0b1-py3-none-any.whl"),
        "pairs": {},
        "sessions": {},
    }
    previous = None
    for label, source in (
        ("reader-A", "participant-pair-A.json"), ("given-A", "cases/A/pair-manifest.json"),
        ("given-B", "cases/B/pair-manifest.json"), ("pair-report", "pair-manifest.json"),
        ("initial-report", "initial-manifest.json"),
    ):
        request = beta / source
        folder = beta / label
        if digest(request) != digest(folder / "manifest.input.json"):
            raise ValueError(label)
        manifest = read(request)
        row = {"manifest_sha256": digest(request)}
        for role in ("start", "final"):
            operand = manifest[role]
            value = digest(request.parent / operand["path"])
            if value != operand["sha256"] or operand["subject_ref"] != "pdb:sha256:" + value:
                raise ValueError(role)
            row[role] = value
        if label in ("given-B", "pair-report"):
            failure = read(folder / "failure.json")
            if failure["status"] != "refused" or (folder / "assessment.json").exists():
                raise ValueError(label)
            row.update(status="refused", reason=failure["reason"])
        else:
            result = read(folder / "assessment.json")
            if (result["manifest_sha256"] != row["manifest_sha256"]
                    or result["pass_criterion_bindings"] or (folder / "failure.json").exists()
                    or result["assessment_verdict_status"] != "informational"):
                raise ValueError(label)
            comparison = [result[key] for key in ("observations", "selection_identity", "coverage")]
            if label == "given-A" and previous != comparison:
                raise ValueError("Authored and supplied measurements differ")
            previous = comparison
            movement = result["observations"]["change_relative_to_input"]
            ca = movement["shared_ca_atoms"]
            heavy = movement["shared_all_heavy_atoms"]
            keys = result["selection_identity"]
            row.update(status="informational", ca=ca["atom_count"],
                       ca_raw_A=ca["unsuperposed_rmsd_angstrom"],
                       ca_fitted_A=ca["kabsch_superposed_ca_rmsd_angstrom"],
                       heavy=heavy["atom_count"], heavy_raw_A=heavy["unsuperposed_rmsd_angstrom"],
                       added=len(keys["added_keys"]), removed=len(keys["removed_keys"]),
                       coverage=result["coverage"])
        receipt["pairs"][label] = row
    for label, source, baseline in (
        ("retained", ROOT / "data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09", "cli-job.json"),
        ("failure", beta / "examples/owned-failed", "cli-failure.json"),
    ):
        folder = host / label
        report = read(folder / "report.json")
        saved = read(folder / "receipt.json")
        cycles = read(folder / "session/agent_session.json")["cycles"]
        if (len(cycles) != 1 or json.loads(cycles[0]["result"]) != saved["reloaded_history"]
                or saved["reloaded_history"] != facts(report, source / "descriptor.json")
                or stable(report) != stable(read(host / baseline))):
            raise ValueError(label)
        receipt["sessions"][label] = saved
    return receipt


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1])), sort_keys=True, indent=2))
