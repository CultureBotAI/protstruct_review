"""Locate first differences in the synthetic fit tests (#2208, #2206, #2213), 2027-01-01.

Inputs are the locked benchmark environment and synthetic test methods only.
Write one JSON record per observation. A completed measurement is distinct
from the pass/fail outcome of each observed unittest. No archived models run.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest
from unittest.mock import patch

import numpy as np
import scipy
from scipy.linalg import _fblas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import test_fixed_population as population  # noqa: E402
import test_fixed_validation as validation  # noqa: E402
import test_solver_stability as replay  # noqa: E402

candidate = population.candidate
solver = replay.check
CASES = {
    "schedule": (replay.ReplayTests, "test_pinned_bundle_and_result_free_plan"),
    "holdout": (population.TestFixedCandidate, "test_exact_artificial_recovery_and_holdouts"),
    "receipt": (validation.TestBundle, "test_default_only_preflights_and_fresh_outputs_are_deterministic"),
}
INPUTS = ("work", "spacing", "atomic", "mask", "scale_state")
STAGES = ("parameters", "atomic_exp_in", "atomic_exp", "solvent_exp_in",
          "solvent_exp", "complex_sum", "magnitude", "prediction")
PAIRS = {"free": 20, "repeat_original": 10, "repeat_free": 10,
         "withheld": 1, "unchanged": 1, "receipt": 1, "changed_work": 1}


def context():
    if sys.version_info[:2] != (3, 12) or any(os.getenv(k) != "1" for k in solver.THREADS):
        raise RuntimeError("Use Python 3.12 with all four registered thread limits set to 1")
    if candidate is not solver.prior.candidate:
        raise RuntimeError("The fits must share the traced candidate module")
    libs = {}
    if sys.platform == "darwin":
        for module in (np.core._multiarray_umath, _fblas):
            lines = subprocess.check_output(["otool", "-L", module.__file__], text=True)
            libs[module.__name__] = [Path(line.split()[0]).name for line in lines.splitlines()[1:]]
    sources = [Path(__file__), ROOT / "uv.lock", *[Path(m.__file__) for m in
               (population, validation, replay, candidate, solver.prior, solver)]]
    return dict(os=platform.system(), release=platform.release(), arch=platform.machine(),
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                linked=libs, threads={k: os.environ[k] for k in solver.THREADS},
                sources={p.name: sha256(p.read_bytes()).hexdigest() for p in sources})


def snapshot(x):
    a = np.asarray(x)
    return (a.dtype.str, a.shape, a.tobytes()), (a.strides, a.ctypes.data % 64)


class Forward:
    """Record the actual ufunc operands and returns without evaluating them twice."""
    def __init__(self):
        self.calls = []
        self.real = candidate.predict

    def apply(self, fn, value):
        call = self.calls[-1]
        call.append(snapshot(value))
        result = fn(value)
        call.append(snapshot(result))
        return result

    def exp(self, value):
        return self.apply(np.exp, value)

    def abs(self, value):
        return self.apply(np.abs, value)

    def predict(self, params, s, fc, fm):
        self.calls.append([snapshot(params)])
        with patch.object(candidate, "np", self):
            result = self.real(params, s, fc, fm)
        self.calls[-1].append(snapshot(result))
        if len(self.calls[-1]) != len(STAGES):
            raise RuntimeError("Forward model structure changed")
        return result


def fit_observer(name, fits):
    def run(*args):
        if name == "schedule":
            work, row = args
            arrays = (work.y, *work.factors, (work.norm, work.scale0, work.scale_cap))
        else:
            arrays = args
        inputs = [snapshot(a) for a in arrays]
        observer = Forward()
        with patch.object(candidate, "predict", observer.predict):
            result = real(*args)
        fits.append((inputs, observer.calls, row if name == "schedule" else result))
        return result

    module = solver if name == "schedule" else candidate
    real = module.fit
    return patch.object(module, "fit", run)


def first_array(names, left, right):
    for field, (x, lx), (y, ly) in zip(names, left, right, strict=True):
        if x != y:
            event = {"first": field, "layout": [lx, ly]}
            if x[:2] == y[:2]:
                vx, vy = (np.frombuffer(a[2], dtype=a[0]) for a in (x, y))
                event["max_abs"] = float(np.max(np.abs(vx - vy)))
            return event
    return None


def compare(left, right):
    a, calls, out = left
    b, other, changed = right
    event = first_array(INPUTS[:len(a)], a, b)
    if event:
        return event
    for i, (x, y) in enumerate(zip(calls, other)):
        event = first_array(STAGES, x, y)
        if event:
            return dict(event, call=i)
    if len(calls) != len(other):
        return {"first": "call_count", "counts": [len(calls), len(other)]}
    if isinstance(out, dict) and out["repeat"] != changed["repeat"]:
        # consensus adds these two fields only to repeat 2. Keep nonzero
        # differences visible. Free-vs-original comparisons use the whole row.
        out = dict(out, repeat=2, repeat_objective_delta=0., repeat_prediction_distance=0.)
    return {"first": "equal" if out == changed else "record"}


def exercise(name, tracing):
    cls, method = CASES[name]
    result = unittest.TestResult()
    fits = []
    if tracing:
        with fit_observer(name, fits):
            cls(method).run(result)
    else:
        cls(method).run(result)
    issues = result.errors + result.failures
    if result.testsRun != 1 or result.skipped or result.errors:
        raise RuntimeError(f"{name} did not complete: {len(result.errors)} errors, {len(result.skipped)} skips")
    return {"passed": result.wasSuccessful(), "failures": len(issues)}, fits


def observe():
    plain = {name: exercise(name, False)[0] for name in CASES}
    traced, comparisons = {}, {}
    for name in CASES:
        traced[name], fits = exercise(name, True)
        if not all(calls for _, calls, _ in fits):
            raise RuntimeError(f"{name} had an empty call trace")
        if name == "schedule":
            slots = solver.schedule() * 2
            for (_, _, row), slot in zip(fits, slots, strict=True):
                if row["status"] != "ok" or any(row[k] != slot[k] for k in ("solver", "repeat", "start_ks_bs")):
                    raise RuntimeError("Missing or reordered fit")
            for group, a, b in (("free", 0, 20), ("repeat_original", 0, 10), ("repeat_free", 20, 30)):
                comparisons[group] = [compare(fits[a+i], fits[b+i]) for i in range(PAIRS[group])]
        elif name == "holdout":
            base, withheld, repeat, changed = fits
            for group, variant in (("withheld", withheld), ("unchanged", repeat), ("changed_work", changed)):
                comparisons[group] = [compare(base, variant)]
        else:
            if len(fits) < 2:
                raise RuntimeError("Receipt replay missing")
            comparisons["receipt"] = [compare(fits[0], fits[1])]
    return dict(plain=plain, traced=traced, pairs=comparisons)

def validate(record, index):
    if record["iteration"] != index or set(record["pairs"]) != set(PAIRS):
        raise ValueError("Wrong observation or groups")
    for mode in ("plain", "traced"):
        outcome = record[mode]
        if set(outcome) != set(CASES) or any(
                status["passed"] is not (status["failures"] == 0) for status in outcome.values()):
            raise ValueError("Incomplete test outcomes")
    for group, size in PAIRS.items():
        cells = record["pairs"][group]
        if len(cells) != size or any(c["first"] not in (*STAGES, *INPUTS, "equal", "record", "call_count")
                                    for c in cells):
            raise ValueError("Missing or unknown comparison")
    if record["pairs"]["changed_work"][0]["first"] != "work":
        raise ValueError("Positive work-change control failed")


def summarize(files):
    rows = []
    for path, expected in zip(files, (1, 19)[:len(files)], strict=True):
        records = [json.loads(s) for s in path.read_text().splitlines()]
        if len(records) != expected:
            raise ValueError("Wrong observation count")
        for i, item in enumerate(records, 1):
            validate(item, i)
            rows.append(item)
    if any(row["context"] != rows[0]["context"] for row in rows):
        raise ValueError("Cannot pool different environments or sources")
    outcomes = {name: Counter(
        ("pass" if row["plain"][name]["passed"] else "fail") + "/" +
        ("pass" if row["traced"][name]["passed"] else "fail") for row in rows)
        for name in CASES}
    pairs = {g: Counter(event["first"] for row in rows for event in row["pairs"][g]) for g in PAIRS}
    return dict(context=rows[0]["context"], observations=len(rows), plain_traced=outcomes, pairs=pairs,
                sha256=[sha256(f.read_bytes()).hexdigest() for f in files])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--summarize", type=Path, nargs="+")
    parser.add_argument("--canary", type=Path, help="Verified first observation for the 19 remaining runs")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.summarize:
        if len(args.summarize) > 2 or args.plan or args.canary:
            parser.error("Supply one canary and optionally its continuation")
        print(json.dumps(summarize(args.summarize), sort_keys=True, allow_nan=False))
        return
    info = context()
    if args.canary and summarize([args.canary])["context"] != info:
        raise ValueError("Canary must match the current environment and sources")
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Supply a new file in an existing directory")
    count = 19 if args.canary else 1
    print(f"{count} observations, {args.output.name}")
    if args.plan:
        return
    with args.output.open("x") as stream:
        for i in range(1, count + 1):
            row = dict(context=info, iteration=i, **observe())
            print(json.dumps(row, sort_keys=True, allow_nan=False), file=stream, flush=True)
            validate(row, i)


if __name__ == "__main__":
    main()
