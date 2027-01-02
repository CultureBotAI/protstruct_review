"""Probe #2206 with the 38 synthetic work rows, 2027-01-01.

Input is the locked environment and test fixture. Write a verified first
block and a bounded series with exact output identities. No study inputs.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from fit_trace_2027_01_01 import CASES, candidate, context, population

PARAMS = (1.25, 4., 0.32, 24.)
METRICS = ("fit_same", "prediction_same", "fit_moved", "prediction_moved",
           "atomic_exp", "atomic_exp_out", "solvent_exp", "solvent_exp_out",
           "magnitude", "magnitude_out")


def work_only():
    cell, rows, factors = population.artificial()
    keys = [h for h, (_, _, free) in rows.items() if not free and h not in {(1, 0, 0), (7, 0, 0)}]
    if len(keys) != 38:
        raise ValueError("Unexpected work population")
    return (np.array([rows[h][0] for h in keys]),
            np.array([cell.calculate_1_d2(h) / 4 for h in keys]),
            np.array([factors[h][0] for h in keys]), np.array([factors[h][1] for h in keys]))


def bits(x):
    a = np.asarray(x)
    if not np.isfinite(a).all():
        raise ValueError("Nonfinite observation")
    return a.dtype.str, a.shape, a.tobytes()


def relocated(x, offset):
    storage = np.empty(x.nbytes + 2048, dtype=np.uint8)
    start = (offset - storage.ctypes.data) % 2048
    moved = np.ndarray(x.shape, x.dtype, buffer=storage, offset=start)
    moved[:] = x
    if moved.ctypes.data % 2048 != offset or bits(x) != bits(moved):
        raise ValueError("Failed to reproduce input at requested offset")
    return moved


def holdout():
    cls, method = CASES["holdout"]
    result = unittest.TestResult()
    cls(method).run(result)
    if result.errors or result.skipped or result.testsRun != 1:
        raise RuntimeError("Incomplete reference test")
    fields = []
    for test, _ in result.failures:
        params = getattr(test, "params", None)
        if not params or "evaluation" not in params or "field" not in params:
            raise RuntimeError("Unexpected failure outside the holdout comparisons")
        fields.append(f"{params['evaluation']} / {params['field']}")
    return fields


def outputs(inputs, magnitude_input, offset=None):
    result = {}
    for name in ("same", "moved"):
        if name == "moved" and offset is None:
            for key in ("fit", "prediction"):
                result[key + "_moved"] = result[key + "_same"]
            continue
        args = inputs if name == "same" else tuple(relocated(a, offset) for a in inputs)
        before = [bits(x) for x in args]
        result["fit_" + name] = np.array(candidate.fit(*args))
        result["prediction_" + name] = candidate.predict(PARAMS, *args[1:])
        if before != [bits(x) for x in args]:
            raise ValueError("Fit or prediction modified an input")
    s = inputs[1]
    # Keep the dependent input to abs fixed even if the exponential differs.
    operands = (("atomic_exp", np.exp, -PARAMS[1] * s),
                ("solvent_exp", np.exp, -PARAMS[3] * s),
                ("magnitude", np.abs, magnitude_input))
    for name, operation, x in operands:
        arg = x if offset is None else relocated(x, offset)
        result[name] = operation(arg)
        out = np.zeros(len(s))
        if offset is not None:
            out = relocated(out, offset)
        result[name + "_out"] = operation(arg, out=out)
    return result


def block(inputs, magnitude_input, reference, index, first):
    failures = holdout()
    offset = 16 * index
    measured = outputs(inputs, magnitude_input, offset)
    changes = {}
    for key in METRICS:
        old, new = reference[key], measured[key]
        if bits(old) != bits(new):
            changes[key] = sha256(new.tobytes()).hexdigest()
            if key not in first:
                pos = int(np.flatnonzero(old.view(np.uint64) != new.view(np.uint64))[0])
                first[key] = dict(block=index, element=pos, reference=old[pos].item().hex(),
                                  observed=new[pos].item().hex(), max_abs=float(np.max(np.abs(old - new))))
    return dict(index=index, offset=offset, failed=failures, different=changes)


def summary(report, expected):
    rows = report["blocks"]
    if len(rows) != expected or set(report["reference"]) != set(METRICS):
        raise ValueError("Incomplete observations")
    for i, row in enumerate(rows, 0 if expected == 1 else 1):
        if (row["index"] != i or row["offset"] != 16*i or not set(row["different"]) <= set(METRICS)
                or any(v == report["reference"][k] for k, v in row["different"].items())):
            raise ValueError("Unexpected comparison")
    differences = Counter(k for r in rows for k in r["different"])
    if set(differences) != set(report["first"]):
        raise ValueError("Missing first difference")
    return {"blocks": expected, "differences": differences, "first": report["first"],
            "holdout_failures": sum(bool(r["failed"]) for r in rows),
            "failed_fields": Counter(f for r in rows for f in r["failed"])}


def save(path, report, expected):
    with path.open("x") as stream:
        json.dump(report, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")
    persisted = json.loads(path.read_text())
    if persisted != report:
        raise ValueError("Incomplete write")
    print(json.dumps(summary(persisted, expected), sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--summarize", type=Path)
    parser.add_argument("--canary", type=Path, help="Verified first block from this environment")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.summarize:
        if args.plan or args.canary:
            parser.error("Use --summarize alone")
        record = json.loads(args.summarize.read_text())
        print(json.dumps(summary(record, 127 if "canary" in record else 1), sort_keys=True))
        return
    info = context()
    info["sources"][Path(__file__).name] = sha256(Path(__file__).read_bytes()).hexdigest()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Use a fresh output file under an existing directory")
    count = 127 if args.canary else 1
    print(f"{count} blocks in a fresh process")
    if args.canary:
        raw = args.canary.read_bytes()
        canary = json.loads(raw)
        summary(canary, 1)
        if "canary" in canary or canary["context"] != info:
            raise ValueError("Require a first block from this environment")
    if args.plan:
        return
    inputs = work_only()
    _, s, fc, fm = inputs
    magnitude_input = fc + PARAMS[2] * np.exp(-PARAMS[3] * s) * fm
    reference = outputs(inputs, magnitude_input)
    initial = [bits(a) for a in inputs]
    report = dict(context=info, first={}, blocks=[],
                  offsets=[a.ctypes.data % 2048 for a in inputs],
                  inputs=[sha256(a.tobytes()).hexdigest() for a in inputs],
                  reference={k: sha256(a.tobytes()).hexdigest() for k, a in reference.items()})
    if args.canary:
        if canary["inputs"] != report["inputs"]:
            raise ValueError("Work data differ from canary")
        report["canary"] = sha256(raw).hexdigest()
    for i in (range(1, 128) if args.canary else range(1)):
        row = block(inputs, magnitude_input, reference, i, report["first"])
        if initial != [bits(a) for a in inputs]:
            raise ValueError("Work data changed across blocks")
        report["blocks"].append(row)
    save(args.output, report, count)


if __name__ == "__main__":
    main()
