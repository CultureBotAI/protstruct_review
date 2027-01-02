"""Check the full synthetic prediction from hosted run 53232742360 (#2206, 2027-01-01).

Read its pinned work-only record. Print exact classifications for each
one-operation replacement. Never change the candidate or fit a model.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from fit_repeat_2027_01_01 import PARAMS, candidate, work_only

RECORD = "fd121e4f18187b1697e61be29cf905cda6b87ecdb68f1e1f5ac789e9d139a72c"
OPERATIONS = ("atomic_exp", "solvent_exp", "magnitude")


def digest(x):
    if x.shape != (38,) or not np.isfinite(x).all():
        raise ValueError("Incomplete work vector")
    return sha256(x.tobytes()).hexdigest()


def compare(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != RECORD:
        raise ValueError("Wrong hosted record")
    record = json.loads(raw)
    ref = record["reference"]
    alternate, = {r["different"]["prediction_moved"] for r in record["blocks"]
                  if "prediction_moved" in r["different"]}
    inputs = work_only()
    if [digest(a) for a in inputs] != record["inputs"]:
        raise ValueError("Different synthetic inputs")
    _, s, fc, fm = inputs
    k, b, ks, bs = PARAMS

    def evaluate(target=None, mode=None):
        def apply(name, operand):
            fn = np.abs if name == "magnitude" else np.exp
            if name != target:
                result = fn(operand)
                if target is None and digest(result) != ref[name]:
                    raise ValueError(f"Reference differs at {name}")
                return result
            if mode == "one":
                return np.array([fn(operand[i:i+1])[0] for i in range(len(operand))])
            scalar = abs if name == "magnitude" else math.exp
            return np.array([scalar(x.item()) for x in operand])

        atomic = apply("atomic_exp", -b * s)
        solvent = apply("solvent_exp", -bs * s)
        return k * atomic * apply("magnitude", fc + ks * solvent * fm)

    baseline = evaluate()
    if digest(baseline) != ref["prediction_same"] or digest(candidate.predict(PARAMS, s, fc, fm)) != digest(baseline):
        raise ValueError("Reference prediction differs")
    matches = {digest(baseline): "reference", alternate: "alternative"}
    results = {}
    for mode in ("one", "python"):
        for name in OPERATIONS:
            values = evaluate(name, mode)
            pin = digest(values)
            changed = int(np.count_nonzero(values.view(np.uint64) != baseline.view(np.uint64)))
            results[f"{mode}_{name}"] = dict(match=matches.get(pin, "neither"), changed=changed, sha256=pin)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    print(json.dumps(compare(parser.parse_args().record), sort_keys=True))
