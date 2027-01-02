"""Probe complex absolute values on disjoint NumPy buffers (#2206), 2027-01-01.

Use the fixed 38-row synthetic input and pinned hosted digests. Write a
one-layout canary or the complete finite grid in a new JSON file.
"""
import argparse
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

import numpy as np

from fit_trace_2027_01_01 import context
from fit_vector_2027_01_01 import PARAMS, RECORD, digest, work_only

TARGET = Path(__file__).resolve().parents[2] / "ref/research/data/fit_trace_2027-01-01/hosted/repeat-rest.json"
GAPS = range(0, 641, 8)
ALIGNMENTS = (0, 16)


def operands():
    raw = TARGET.read_bytes()
    if sha256(raw).hexdigest() != RECORD:
        raise ValueError("Unexpected target")
    record = json.loads(raw)
    ref = record["reference"]
    other, = {r["different"]["prediction_moved"] for r in record["blocks"]
              if "prediction_moved" in r["different"]}
    inputs = work_only()
    if [digest(a) for a in inputs] != record["inputs"]:
        raise ValueError("Different synthetic work arrays")
    _, s, fc, fm = inputs
    k, b, ks, bs = PARAMS
    atomic, solvent = np.exp(-b * s), np.exp(-bs * s)
    if digest(atomic) != ref["atomic_exp"] or digest(solvent) != ref["solvent_exp"]:
        raise ValueError("Exponential result differs")
    z = fc + ks * solvent * fm
    scalar = np.array([abs(x.item()) for x in z])
    return z, k * atomic, ref, other, digest(scalar)


def measure(canary):
    z, scale, ref, other, scalar = operands()
    outputs = {}
    # Keep both allocations alive. Only the result location moves per grid.
    owners = [np.empty(4096, dtype=np.uint8) for _ in ALIGNMENTS]
    for alignment, owner in zip(ALIGNMENTS, owners, strict=True):
        start = 1536 + (alignment - owner.ctypes.data) % 64
        x = np.ndarray(z.shape, z.dtype, buffer=owner, offset=start)
        x[:] = z
        if x.ctypes.data % 64 != alignment or x.tobytes() != z.tobytes():
            raise ValueError("Wrong input layout or bytes")
        for side in ("before", "after"):
            values = outputs[f"{alignment}_{side}"] = []
            for gap in GAPS:
                pos = start - gap - z.size * 8 if side == "before" else start + x.nbytes + gap
                y = np.ndarray(z.shape, np.float64, buffer=owner, offset=pos)
                distance = max(x.ctypes.data - y.ctypes.data - y.nbytes,
                               y.ctypes.data - x.ctypes.data - x.nbytes)
                if np.shares_memory(x, y) or distance != gap:
                    raise ValueError("Unexpected byte ranges")
                y.fill(np.nan)
                np.absolute(x, out=y)
                if x.tobytes() != z.tobytes():
                    raise ValueError("Input overwritten")
                mag, pred = digest(y), digest(scale * y)
                if mag == ref["magnitude"] and pred == ref["prediction_same"]:
                    values.append("reference")
                elif mag == scalar and pred == other:
                    values.append("alternative")
                else:
                    values.append(f"other:{mag}:{pred}")
                if canary:
                    return outputs
    return outputs


def intervals(outputs, canary=False):
    expected = ["0_before"] if canary else [f"{a}_{s}" for a in ALIGNMENTS for s in ("before", "after")]
    if set(outputs) != set(expected):
        raise ValueError("Incomplete layouts")
    groups = {}
    for label, rows in outputs.items():
        if len(rows) != (1 if canary else len(GAPS)):
            raise ValueError("Incomplete gap series")
        groups[label] = []
        for result, indices in groupby(enumerate(rows), lambda item: item[1]):
            offsets = [GAPS[i] for i, _ in indices]
            groups[label].append([offsets[0], offsets[-1], result])
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--canary", type=Path, help="Prior verified layout, required to run the full grid")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Supply a fresh output under an existing directory")
    info = context()
    for name in ("fit_vector_2027_01_01.py", "fit_repeat_2027_01_01.py", Path(__file__).name):
        info["sources"][name] = sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
    report = {"context": info, "target": RECORD}
    if args.canary:
        raw = args.canary.read_bytes()
        previous = json.loads(raw)
        if previous["context"] != info or previous["target"] != RECORD or "canary" in previous:
            raise ValueError("Different canary context")
        intervals(previous["layouts"], True)
        report["canary"] = sha256(raw).hexdigest()
    print("Complete grid" if args.canary else "One canary layout")
    if args.plan:
        return
    report["layouts"] = measure(not args.canary)
    with args.output.open("x") as f:
        json.dump(report, f, sort_keys=True, allow_nan=False)
        f.write("\n")
    data = json.loads(args.output.read_bytes())
    if data != report:
        raise ValueError("Incomplete write")
    print(json.dumps(intervals(data["layouts"], not args.canary), sort_keys=True))


if __name__ == "__main__":
    main()
