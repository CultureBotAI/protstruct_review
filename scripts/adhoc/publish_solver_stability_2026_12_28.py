"""Publish the #2154 M5 plan and four work-fit receipts, 2026-12-28.

Input is the completed private stability28 directory. A new output directory
receives the same JSON with only the executable path replaced. plan_sha256
in the case reports identifies the original plan before path substitution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path


def publish(source: Path, destination: Path) -> None:
    paths = [source / "plan.json", *(source / c / "report.json" for c in ("1SAR", "6QX0", "9TEU", "6LE5"))]
    plan = paths[0].read_bytes()
    pin = sha256(plan).hexdigest()
    executable = json.loads(plan)["context"]["executable"]
    if not executable.endswith("/.venv/bin/python"):
        raise ValueError("unexpected interpreter")
    outputs = {}
    for path in paths:
        raw = path.read_bytes()
        record = json.loads(raw)
        case = record["case"]
        if record["status"] != "complete" or record["context"]["executable"] != executable:
            raise ValueError("incomplete or inconsistent receipt")
        if path != paths[0] and (case != path.parent.name or record["plan_sha256"] != pin):
            raise ValueError("case or plan mismatch")
        record["context"]["executable"] = "<worktree>/.venv/bin/python"
        public = raw.replace(executable.encode(), record["context"]["executable"].encode())
        if json.loads(public) != record or b"/Users/" in public:
            raise ValueError("unexpected path or substitution")
        name = f"{case or 'plan'}.json"
        outputs[name] = public
        print(sha256(raw).hexdigest(), name)
    destination.mkdir(exist_ok=False)
    for name, data in outputs.items():
        (destination / name).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    publish(args.source, args.destination)
