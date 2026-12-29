"""Publish the #2154 M5 plan and four work-fit receipts, 2026-12-28.

Input is the completed private stability28 directory. A new output directory
receives the same JSON with only the executable path replaced. plan_sha256
in the case reports identifies the original plan before path substitution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re


CASES = ("1SAR", "6QX0", "9TEU", "6LE5")
LAUNCH = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "PYTHONHASHSEED": "0"}
THREADS = dict.fromkeys(("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"), "1")
PORTABLE_PYTHON = "<worktree>/.venv/bin/python"
# Absolute path at the start of a field or inside a solver message.
ABSOLUTE_PATH = re.compile(r"(?<![\w.>/\\-])(?:/|[A-Za-z]:[\\/]|\\\\)")


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate receipt field")
    return fields


def check_paths(value):
    if isinstance(value, dict):
        for key, item in value.items():
            check_paths(key)
            check_paths(item)
    elif isinstance(value, list):
        for item in value:
            check_paths(item)
    elif isinstance(value, str) and value != LAUNCH["PATH"] and ABSOLUTE_PATH.search(value):
        raise ValueError("local path in portable receipt")


def portable_bytes(raw, record):
    context = record["context"]
    public = raw.replace(json.dumps(context["executable"]).encode(), json.dumps(PORTABLE_PYTHON).encode())
    expected = {**record, "context": {**context, "executable": PORTABLE_PYTHON}}
    if json.loads(public) != expected:
        raise ValueError("unexpected executable substitution")
    check_paths(expected)
    return public


def publish(source: Path, destination: Path) -> None:
    raw = (source / "plan.json").read_bytes()
    pin = sha256(raw).hexdigest()
    plan = json.loads(raw, object_pairs_hook=unique_fields)
    if plan["case"] is not None or plan["status"] != "complete":
        raise ValueError("expected a complete plan with a null case")
    cases = plan["cases"]
    if tuple(cases) != CASES or any(entry["status"] != "checked" for entry in cases.values()):
        raise ValueError("expected all four checked cases in the registered order")
    context = plan["context"]
    if context["launch"] != LAUNCH or context["threads"] != THREADS:
        raise ValueError("unexpected launch environment")
    executable = context["executable"]
    root = PurePosixPath(executable.removesuffix("/.venv/bin/python"))
    if not root.is_absolute() or ".." in root.parts or f"{root}/.venv/bin/python" != executable:
        raise ValueError("unexpected interpreter")
    outputs = {"plan.json": (pin, portable_bytes(raw, plan))}
    for case in CASES:
        raw = (source / case / "report.json").read_bytes()
        record = json.loads(raw, object_pairs_hook=unique_fields)
        if record["case"] != case or record["plan_sha256"] != pin or record["inputs"] != cases[case]["inputs"]:
            raise ValueError("case or plan mismatch")
        if record["status"] != "complete" or record["context"] != context:
            raise ValueError("incomplete or inconsistent receipt")
        outputs[f"{case}.json"] = (sha256(raw).hexdigest(), portable_bytes(raw, record))
    destination.mkdir(exist_ok=False)
    for name, (digest, data) in outputs.items():
        (destination / name).write_bytes(data)
        print(digest, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    publish(args.source, args.destination)
