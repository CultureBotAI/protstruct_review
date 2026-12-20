"""Locate #2063 exact-replay differences on Ubuntu, 2026-12-19.

Input is the retained 1D3Z first-use example and its locked environment.
Output is a bounded JSON comparison of runtime settings and exact equality.
Intermediate arrays travel only through an in-memory pipe to the parent.
This diagnostic never replaces the first-use check or its reference data.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import multiprocessing
import os
from pathlib import Path
import platform
import sys
from unittest.mock import patch


def _kernel(np):
    """Report the kernel actually selected by the locked Linux NumPy wheel."""
    if sys.platform != "linux":
        return "not-linux"
    libraries = list((Path(np.__file__).resolve().parents[1] / "numpy.libs").glob("*openblas*.so*"))
    if len(libraries) != 1:
        return "unavailable"
    lib = ctypes.CDLL(str(libraries[0]))
    for symbol in ("openblas_get_corename64_", "openblas_get_corename"):
        query = getattr(lib, symbol, None)
        if query is not None:
            query.restype = ctypes.c_char_p
            return query().decode("ascii")
    return "unavailable"


def _observe(settings, channel):
    # Use a fresh interpreter for each condition. Imports initialize CPU dispatch.
    os.environ.update(settings)
    import assessment_first_use_2026_12_08 as example
    import biotite
    import biotite.structure as structure
    import numpy as np
    import scipy

    def exact(observation):
        try:
            example._check_nmr_replay(observation, example._read_nmr_observation())
        except ValueError as exc:
            if exc.args != (example.ReplayRefusal.NMR_VALUES,):
                raise RuntimeError("Unexpected first-use refusal") from None
            return False
        return True

    plain = exact(example.nmr_observation())
    trace = {}

    def capture(key, array):
        trace[key] = (array.shape, array.dtype.str, array.tobytes())

    svd = np.linalg.svd
    fit = structure.superimpose

    def factor(cov, *args, **kwargs):
        capture("covariance", cov)
        u, s, v = svd(cov, *args, **kwargs)
        capture("svd_left", u)
        capture("svd_right", v)
        return u, s, v

    def align(*args, **kwargs):
        model, transform = fit(*args, **kwargs)
        capture("rotation", transform.rotation)
        capture("fitted", model.coord)
        return model, transform

    with patch.object(np.linalg, "svd", factor), patch.object(structure, "superimpose", align):
        obs = example.nmr_observation()
    capture("rmsf", np.asarray(obs["result"]["rmsf_values"]))
    if list(trace) != ["covariance", "svd_left", "svd_right", "rotation", "fitted", "rmsf"]:
        raise RuntimeError("Missing expected numerical stages")
    channel.send(({
        "kernel": _kernel(np), "exact": plain, "instrumented_exact": exact(obs),
        "python": platform.python_version(), "numpy": np.__version__,
        "scipy": scipy.__version__, "biotite": biotite.__version__,
    }, trace))


def _run(settings):
    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    process = context.Process(target=_observe, args=(settings, writer))
    process.start()
    writer.close()
    try:
        if not reader.poll(90):
            raise RuntimeError("Observation timed out")
        result = reader.recv()
    finally:
        reader.close()
        process.join(5)
        if process.is_alive():
            process.terminate()
            process.join()
    if process.exitcode:
        raise RuntimeError("Observation failed")
    return result


def _conditions():
    yield "default", {}
    if sys.platform != "linux" or platform.machine() != "x86_64":
        return
    flags = set.intersection(*(set(line.split(":", 1)[1].split())
                               for line in Path("/proc/cpuinfo").read_text().splitlines()
                               if line.startswith("flags")))
    yield "one_thread", {"OPENBLAS_NUM_THREADS": "1"}
    if "sse4_2" in flags:
        yield "nehalem", {"OPENBLAS_CORETYPE": "Nehalem"}
    if {"avx2", "fma", "bmi2"}.issubset(flags):
        yield "haswell", {"OPENBLAS_CORETYPE": "Haswell"}
    if {"avx512f", "avx512vl", "avx512dq", "avx512bw", "avx512cd"}.issubset(flags):
        yield "skylakex", {"OPENBLAS_CORETYPE": "SkylakeX"}
    if "avx" in flags:
        yield "numpy_no_avx", {"NPY_DISABLE_CPU_FEATURES": "AVX,FMA3,AVX2,AVX512F"}
    yield "repeat_default", {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="also exercise supported Linux controls")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = []
    for name, settings in _conditions():
        data, trace = _run(settings)
        if name == "default":
            reference = trace
        data["condition"] = name
        data["same_as_default"] = {key: value == reference[key] for key, value in trace.items()}
        records.append(data)
        if not args.compare:
            break
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({"machine": platform.machine(), "records": records}, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
