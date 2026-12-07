#!/usr/bin/env python3
"""Retrospective build-8189 provenance and a narrow future observer-build CLI.

This file was added after accepted build 8189, in response to issue #1907. It was
not used to produce that build. The nonexecuted source_history files preserve the
executed Python glue and its retrospectively saved invocation; neither this file nor those
later copies prove pre-execution chronology.

Inputs for future use: the repository's pinned Probe source closure, existing
observer helper/include, an explicit compiler and a fresh output directory.
Outputs: the existing build helper's source/build/log artifacts and JSON receipt.
All build, destination and source checks remain owned by that existing helper.
There is no build on import, no native scientific run, and no new build framework.

Accepted historical build identity (not a promise about a future rebuild):
binary: 56667ad866d2d0b270ab407229b199a7e1d1899e4b49c551b2669fd73ad2eabe
helper: 070003e008a24d825326006ff6adaec14116bbeb9f336a4949612fd6bfb0c4a6
include: 857a8e2435a5551b02b032b9c6c7c84c52157a0238a0709db8a11310c80ed732
Exact retrospective archives, relative to this script:
source_history/2026_12_06_probe_observer_build.py.source
source_history/2026_12_06_probe_observer_build.invocation.txt
Canonical retained originals remain in the root coordination evidence under
.orchestration/evidence/8189-observer-build-attempt01/.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="Fresh separate build destination; existing helper checks apply.")
    parser.add_argument("--compiler", type=Path, required=True,
                        help="Explicit compiler executable; no installation is performed.")
    args = parser.parse_args(argv)
    repository = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repository / "scripts"))
    from onesar_probe_observer import build_observer

    receipt = build_observer(
        repository / "ref/research/data/probe_835c2c63_source",
        args.output_dir,
        args.compiler,
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
