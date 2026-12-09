"""Installed command line for the deliberately bounded informational beta."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    pair = commands.add_parser("pair", help="Measure a declared PDB pair", allow_abbrev=False)
    pair.add_argument("manifest", type=Path)
    pair.add_argument("--output-dir", required=True, type=Path)
    job = commands.add_parser("job", help="Report one explicit retained-job descriptor", allow_abbrev=False)
    job.add_argument("descriptor", type=Path)
    job.add_argument("--output-file", type=Path, help="New JSON file; otherwise print to stdout")
    replay = commands.add_parser("replay-t05", help="Replay an external, hash-identified T05 bundle", allow_abbrev=False)
    replay.add_argument("evidence_root", type=Path)
    replay.add_argument("--manifest-sha256", required=True)
    replay.add_argument("--output-file", type=Path, help="New JSON file; otherwise print to stdout")
    examples = commands.add_parser("examples", help="Copy complete owned examples to a fresh directory", allow_abbrev=False)
    examples.add_argument("destination", type=Path)
    args = parser.parse_args(argv)
    if args.command == "pair":
        from ._internal.assess_pair import main as pair_main

        return pair_main([str(args.manifest), "--output-dir", str(args.output_dir)])

    from .api import copy_examples, replay_t05, report_retained_job

    try:
        if args.command == "examples":
            result = copy_examples(args.destination)
        elif args.command == "job":
            result = report_retained_job(args.descriptor)
        else:
            result = replay_t05(args.evidence_root, manifest_sha256=args.manifest_sha256)
        serialized = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        output = getattr(args, "output_file", None)
        if output is not None:
            with output.open("x", encoding="utf-8") as handle:
                handle.write(serialized)
            print(output)
        else:
            sys.stdout.write(serialized)
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "refused", "error_type": type(error).__name__,
                          "reason": str(error)}, allow_nan=False))
        print(f"protstruct-review refused: {error}", file=sys.stderr)
        return 2
    return 0
