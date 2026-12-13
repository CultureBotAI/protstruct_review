#!/usr/bin/env python3
"""Trace eligibility changes in the December 9 1SAR pilot (post-beta plan, 2026-12-11).

Inputs: attempt01 manifest and its two retained MTZ files. Output: JSON on stdout.
Run from the locked benchmark environment; the released report stays unchanged.
"""
import hashlib
import json
import math
from pathlib import Path
import tempfile

import gemmi


ROOT = Path(__file__).resolve().parents[2]
ATTEMPT = ROOT / "data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01"
MANIFEST_SHA = "9b162742515fe2bebcd32021105d1d276eea6eb5cc129fa27f13a0e85be7ac1d"


def table(path, digest):
    snapshot = path.read_bytes()
    if hashlib.sha256(snapshot).hexdigest() != digest:
        raise ValueError(f"unexpected retained file: {path.name}")
    # Gemmi 0.7.5 reads MTZs by path. The held anonymous file makes that path
    # refer to the verified snapshot on Linux/macOS, never a reopened input.
    with tempfile.TemporaryFile() as verified:
        verified.write(snapshot)
        verified.flush()
        verified.seek(0)
        mtz = gemmi.read_mtz_file(f"/dev/fd/{verified.fileno()}")
    labels = mtz.column_labels()
    if labels[:3] != ["H", "K", "L"] or len(set(labels)) != len(labels):
        raise ValueError("expected unique column labels and leading H,K,L")
    rows = {}
    for raw_row in mtz.array:
        hkl = tuple(map(int, raw_row[:3]))
        if tuple(raw_row[:3]) != hkl or hkl in rows:
            raise ValueError(f"invalid or repeated Miller index: {hkl}")
        rows[hkl] = dict(zip(labels[3:], map(float, raw_row[3:]), strict=True))
    return rows


def eligible(row, labels, flags):
    amplitude, sigma, flag = (row[label] for label in labels)
    return math.isfinite(amplitude) and math.isfinite(sigma) and sigma > 0 and flag in flags


def cells(row):
    # All non-HKL columns. Null denotes a missing (NaN) MTZ cell.
    return {label: None if math.isnan(value) else value for label, value in row.items()}


def main():
    manifest = (ATTEMPT / "manifest.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != MANIFEST_SHA:
        raise ValueError("unexpected pilot manifest")
    audit = json.loads(manifest)["report"]["reflection_retention"]["audit"]
    before = table(ATTEMPT / "original.mtz", audit["input_sha256"])
    after = table(ATTEMPT / "jobs/refine/work/reporting_pilot_001.mtz", audit["output_sha256"])
    ilabels, olabels = audit["input_labels"], audit["output_labels"]
    usable_in = {h for h, row in before.items() if eligible(row, ilabels, audit["flag_values"])}
    usable_out = {h for h, row in after.items() if eligible(row, olabels, audit["flag_values"])}
    invalidated = sorted((usable_in & after.keys()) - usable_out)
    added = sorted(after.keys() - before.keys())
    if (invalidated != list(map(tuple, audit["invalidated_input_hkls"]))
            or len(added) != audit["added_raw_rows"]
            or len(usable_in) != audit["input"]["eligible_rows"]
            or len(usable_out) != audit["output"]["eligible_rows"]
            or before.keys() - after.keys() or usable_out - usable_in):
        raise ValueError("joined populations disagree with the registered pilot")
    for hkl in usable_out:
        if [before[hkl][k] for k in ilabels] != [after[hkl][k] for k in olabels]:
            raise ValueError(f"selected observations or flags changed at {hkl}")
    result = {
        "manifest_sha256": MANIFEST_SHA, "input_sha256": audit["input_sha256"],
        "output_sha256": audit["output_sha256"], "gemmi_version": gemmi.__version__,
        "input_labels": ilabels, "output_labels": olabels, "free_value": audit["free_value"],
        "missing_cell": "null represents MTZ NaN; input is absent on output-only HKLs",
        "input_raw": len(before), "output_raw": len(after),
        "input_eligible": len(usable_in), "output_eligible": len(usable_out),
        "input_free": sum(before[h][ilabels[2]] == audit["free_value"] for h in usable_in),
        "output_free": sum(after[h][olabels[2]] == audit["free_value"] for h in usable_out),
        "eligible_zero_amplitude_hkls": sorted(h for h in usable_in if before[h][ilabels[0]] == 0),
        "invalidated": [{"hkl": h, "input": cells(before[h]), "output": cells(after[h])} for h in invalidated],
        "added": [{"hkl": h, "output": cells(after[h])} for h in added],
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
