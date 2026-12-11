#!/usr/bin/env python3
"""Exercise the real bounded packaging hook; authored 2026-12-08.

Inputs: --source-root (defaults to this checkout), its six canonical pinned
modules, and a separate environment with hatchling==1.33.0. Invoke this source
helper by filename so its sibling hook is imported directly; it is not an
installed-product smoke or part of the default development dependency group.
Outputs: fresh --output-dir with owned source copies, hook outputs, checks.json,
and failure.json on unexpected failure. Canonical inputs are never rewritten.
No scientific/product module is imported and no native tool is executed.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
from types import SimpleNamespace
import traceback
from unittest.mock import patch

import package_build_hook_2026_12_08 as build_hook


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")


def run(args):
    require(importlib.metadata.version("hatchling") == "1.33.0", "use the pinned Hatchling 1.33.0 build environment")
    canonical = {name: (args.source_root / "scripts" / name).read_bytes()
                 for name in build_hook.IMPORTS}
    require(len(canonical) == 6, "expected exactly the six reviewed canonical modules")
    identities = {name: digest(raw) for name, raw in canonical.items()}
    require(identities == {name: row[0] for name, row in build_hook.IMPORTS.items()},
            "canonical source identities differ from the reviewed hook inputs")
    receipts = {}
    for case in ("unchanged-success", "source-drift", "missing-block", "no-op"):
        root = args.output_dir / case
        source_dir = root / "source" / "scripts"
        source_dir.mkdir(parents=True)
        for name, raw in canonical.items():
            (source_dir / name).write_bytes(raw)
        adaptations = dict(build_hook.IMPORTS)
        name = "assess_pair.py"
        expected, replacements = adaptations[name]
        if case == "source-drift":
            (source_dir / name).write_bytes(canonical[name] + b"\n")
        elif case == "missing-block":
            adaptations[name] = (expected, (("not_a_source_import_block_1955", replacements[0][1]), *replacements[1:]))
        elif case == "no-op":
            adaptations[name] = (expected, ((replacements[0][0], replacements[0][0]), *replacements[1:]))
        before = {name: digest((source_dir / name).read_bytes()) for name in canonical}
        receiver = SimpleNamespace(target_name="wheel", root=str(root / "source"),
                                   directory=str(root / "build"))
        build_data = {"force_include": {}}
        refusal = None
        with patch.object(build_hook, "IMPORTS", adaptations):
            try:
                # Invoke the actual hook implementation. The receiver supplies
                # only the three documented build properties that it consumes.
                build_hook.CustomBuildHook.initialize(receiver, "standard", build_data)
            except ValueError as error:
                refusal = str(error)
        if case == "unchanged-success":
            require(refusal is None, f"unchanged inputs were refused: {refusal}")
            require(set(build_data["force_include"].values()) == {
                "protstruct_review/_internal/" + name for name in canonical
            }, "successful hook did not emit exactly the six private copies")
            outputs = {destination: digest(Path(source).read_bytes())
                       for source, destination in build_data["force_include"].items()}
            require(all(outputs["protstruct_review/_internal/" + name] != identities[name]
                        for name in canonical), "a required adaptation produced unchanged bytes")
            receipts[case] = {"status": "passed", "source_sha256": before, "output_sha256": outputs}
        else:
            expected_error = {
                "source-drift": "Packaging input changed: scripts/assess_pair.py; review the bounded import adaptation",
                "missing-block": "Expected exactly one packaging import block: assess_pair.py",
                "no-op": "Packaging import adaptation must be new and nonempty: assess_pair.py",
            }[case]
            require(refusal == expected_error, f"{case} did not reach its intended refusal: {refusal}")
            receipts[case] = {"status": "expected_refusal", "reason": refusal, "source_sha256": before}
        require({name: digest((source_dir / name).read_bytes()) for name in canonical} == before,
                f"{case}: hook modified its owned input copies")
        require({name: (args.source_root / "scripts" / name).read_bytes() for name in canonical} == canonical,
                f"{case}: canonical source files changed")
    save(args.output_dir / "checks.json", {"status": "passed", "hatchling": "1.33.0",
                                           "canonical_sha256": identities, "cases": receipts})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    args.source_root = args.source_root.resolve()
    args.output_dir = args.output_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    try:
        run(args)
    except Exception as error:
        save(args.output_dir / "failure.json", {"type": type(error).__name__, "reason": str(error),
                                              "traceback": traceback.format_exc()})
        raise


if __name__ == "__main__":
    main()
