#!/usr/bin/env python3
"""Retain one version-only qualification using the existing isolated probe.

This helper never launches refinement, imports installed PHENIX modules, changes
vendor files, or alters probe status policy. Named-file stability is not runtime
image attestation. PRIMARY supplies a fresh durable output directory and runs
the required source review before executing this helper.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys


sys.dont_write_bytecode = True
REPO_ROOT = Path(__file__).resolve().parents[2]
MODULES = ("phenix_refinement_capture", "toolchain", "refinement_cache")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def pin(path: Path) -> dict:
    data = path.read_bytes()
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def admit_output(raw: Path, prefix: Path, qualification: Path) -> Path:
    target = raw.expanduser().absolute()
    if target.exists() or target.is_symlink():
        raise ValueError("Version output destination must be new")
    parent = target.parent
    if not parent.is_dir() or parent.resolve(strict=True) != parent:
        raise ValueError("Version output parent must already exist as a physical path")
    for protected in (prefix, qualification.parent, REPO_ROOT / "scripts"):
        if within(target, protected) or within(protected, target):
            raise ValueError("Version output overlaps installation, input evidence, or helper sources")
    target.mkdir()
    return target


def qualify(prefix: Path, qualification_path: Path, output: Path) -> bool:
    started = now()
    expected = {name: REPO_ROOT / "scripts" / (name + ".py") for name in MODULES}
    before_inputs = {
        "helper": pin(Path(__file__).resolve()),
        "qualification": pin(qualification_path),
        "modules": {name: pin(path) for name, path in expected.items()},
    }
    write(output / "inputs-before.json", before_inputs)
    control = os.environ.get("PYTHONDONTWRITEBYTECODE")
    receipt = {
        "started_at": started, "argv": list(sys.orig_argv), "phenix_prefix": str(prefix),
        "bytecode_control": {"PYTHONDONTWRITEBYTECODE": control},
        "native_refinement_performed": False, "version_probe_called": False,
        "provider_calls_performed": False, "runtime_image_coverage": "not_assessed",
        "complete": False,
    }
    collector = None
    qualification = None
    snapshot_before = None
    error = None
    try:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        loaded = {name: importlib.import_module(name) for name in MODULES}
        for name, module in loaded.items():
            actual = Path(module.__file__).resolve(strict=True)
            if actual != expected[name].resolve(strict=True) or pin(actual) != before_inputs["modules"][name]:
                raise ValueError("Selected checkout module identity mismatch: " + name)
        collector = loaded["phenix_refinement_capture"]
        receipt["holds"] = json.loads(json.dumps(collector.HOLDS))
        if control != "1":
            raise ValueError("Require PYTHONDONTWRITEBYTECODE=1 before the version probe")
        qualification_bytes = qualification_path.read_bytes()
        if hashlib.sha256(qualification_bytes).hexdigest() != before_inputs["qualification"]["sha256"]:
            raise ValueError("Qualification changed before validation")
        qualification = collector._validate_qualification(collector._json(qualification_bytes, "static qualification"))
        snapshot_before = collector._source_snapshot(prefix, qualification)
        collector._validate_snapshot(snapshot_before, qualification)
        write(output / "named-identities-before.json", snapshot_before)
        receipt["probe_started_at"] = now()
        receipt["version_probe_called"] = True
        build = loaded["toolchain"].phenix_build_evidence(configured_bin=prefix / "phenix_bin")
        receipt["probe_returned_at"] = now()
        # Preserve the complete returned record before testing build admission.
        write(output / "build-evidence.json", build)
        collector._validate_build(build, snapshot_before)
        receipt["build_admission"] = "existing_measured_build_predicate_and_capture_identity_joins"
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        after = {}
        try:
            after = {
                "helper": pin(Path(__file__).resolve()),
                "qualification": pin(qualification_path),
                "modules": {name: pin(path) for name, path in expected.items()},
            }
            write(output / "inputs-after.json", after)
            receipt["input_identities_equal"] = after == before_inputs
            if after != before_inputs:
                raise ValueError("Helper, modules, or qualification changed during version qualification")
            if collector is not None:
                receipt["holds_unchanged"] = (
                    json.dumps(collector.HOLDS, sort_keys=True)
                    == json.dumps(receipt["holds"], sort_keys=True)
                )
                if not receipt["holds_unchanged"]:
                    raise ValueError("Scientific holds changed during version qualification")
            if collector is not None and qualification is not None and snapshot_before is not None:
                snapshot_after = collector._source_snapshot(prefix, qualification)
                collector._validate_snapshot(snapshot_after, qualification)
                write(output / "named-identities-after.json", snapshot_after)
                receipt["named_identities_equal"] = snapshot_after == snapshot_before
                if snapshot_after != snapshot_before:
                    raise ValueError("Named source or tool identities changed during the version probe")
        except BaseException as exc:
            receipt["postflight_error"] = {"type": type(exc).__name__, "message": str(exc)}
            if error is None:
                error = receipt["postflight_error"]
        receipt["finished_at"] = now()
        receipt["error"] = error
        receipt["complete"] = error is None and receipt.get("named_identities_equal") is True
        write(output / ("complete.json" if receipt["complete"] else "failure.json"), receipt)
    return receipt["complete"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phenix-prefix", type=Path, required=True)
    parser.add_argument("--qualification", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    output = None
    try:
        prefix = args.phenix_prefix.expanduser().resolve(strict=True)
        qualification = args.qualification.expanduser().resolve(strict=True)
        if not prefix.is_dir() or not qualification.is_file():
            raise ValueError("Require an existing installation prefix and qualification file")
        output = admit_output(args.output_dir, prefix, qualification)
        return 0 if qualify(prefix, qualification, output) else 1
    except (OSError, ValueError) as exc:
        if output is not None and not (output / "failure.json").exists():
            write(output / "failure.json", {
                "complete": False, "finished_at": now(),
                "error": {"type": type(exc).__name__, "message": str(exc)},
                "native_refinement_performed": False, "runtime_image_coverage": "not_assessed",
            })
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
