"""Read actual model_vs_data arrays for #1047/#1048, 2026-12-24.

Under phenix.python, read the pinned model and reflections from the private
job directory. Save only observations and metadata to native.json.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

from mmtbx import model_vs_data


def observations(data, flags):
    if flags is None or data.sigmas() is None or data.anomalous_flag() or flags.anomalous_flag():
        raise ValueError("Expected merged amplitudes with sigmas and existing flags")
    if not (len(data.indices()) == len(data.data()) == len(data.sigmas()) == len(flags.data())):
        raise ValueError("Inconsistent array sizes")
    if list(data.indices()) != list(flags.indices()):
        raise ValueError("Native flag array is not aligned")
    return [[h, k, l, f, sigma, free] for (h, k, l), f, sigma, free in
            zip(data.indices(), data.data(), data.sigmas(), flags.data())]


def main():
    # The command returns only the last model. Observe the pinned function
    # on return to retain the original arrays and first scoring block too.
    captured = []

    def on_return(frame, event, arg):
        if event == "return" and arg is not None:
            local = frame.f_locals
            captured.append((local["f_obs"], local["r_free_flags"], local["fmodel_cut"],
                             local["test_flag_value"], local["scattering_table"], arg))
        return on_return

    def on_call(frame, event, arg):
        if frame.f_code is model_vs_data.run.__code__:
            frame.f_trace_lines = False
            return on_return
        return None

    previous = sys.gettrace()
    try:
        sys.settrace(on_call)
        final = model_vs_data.run(sys.argv[1:])
    finally:
        sys.settrace(previous)
    (data, flags, first, code, table, returned), = captured
    if final is not returned or code is None:
        raise ValueError("No unique flagged native readout")
    stages = {"extracted": observations(data, flags),
              "first": observations(first.f_obs(), first.r_free_flags()),
              "returned": observations(final.f_obs(), final.r_free_flags())}
    source = Path(model_vs_data.__file__)
    record = {"source_sha256": sha256(source.read_bytes()).hexdigest(),
              "arguments": sys.argv[1:], "free_value": code, "scattering": table,
              "second_block": first is not final, "stages": stages}
    with open("native.json", "x") as stream:
        json.dump(record, stream, allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
