"""Prepare development-only inputs for #1047 and #1048, 2026-12-23.

Read pinned coordinate and structure-factor mmCIF. Write a private measured-only
MTZ and a public input receipt. Preserve the submitted free set, never infer
a flag value from frequency. Do not create trial or evaluation outcomes.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import gemmi
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from adhoc.tier_source_2026_12_23 import CONTROLS  # noqa: E402
from phenix_stage2_profiles import resolution_tier  # noqa: E402
from phenix_stage3_intake import MIN_COMPLETENESS_PERCENT, _validate_reflection_gates  # noqa: E402
from phenix_stage3_evaluators import extract_mtz_reciprocal_source_observations  # noqa: E402

PINS = {
    "3G7M-sf.cif": "11ca8075850d5470d730a93014fd4515dbcf3360719ef472de787781a8b01db5",
    "3G7M.cif": "7a59a8d59d10f13a9133b6fd4e40fa54c9b270a5fd558c0e0bb9f2aec79169a3",
    "6QX0-sf.cif": "ec0ce72324d4f270bb24a2fa5921122c117c1ae906f7f3e07729f48cae95d79c",
    "6QX0.cif": "aceae82bbe11372ed819db63f51d901c5e0518a13400f9327d8828e26cabe980",
    "6TPW-sf.cif": "d1df0d80d562fb30366733442c7e8d51ef8019931aee1db85eeb6c7247bbb9b1",
    "6TPW.cif": "747e517decd9a7d69c05a13c4bdff73ee4c37c948f6531f0b9a4f8451d13ea90",
    "6LE5.cif": "802dcd14ec43dddcdaf20ffb2b47c6bac7c11e583e575705c86e3e0b500744c6",
    "6LE5-sf.cif": "d53a6334fc2018c771165fd60ee409986ad4df1bac19e6e3e177464b686897a7"
}
LABELS = ("FOBS", "SIGFOBS", "R-free-flags")


def checked(cache, name):
    data = (cache / name).read_bytes()
    if sha256(data).hexdigest() != PINS[name]:
        raise ValueError(f"Wrong input digest for {name}")
    return gemmi.cif.read_string(data).sole_block()


def context(block):
    params = [float(block.find_value("_cell." + field)) for field in
              ("length_a", "length_b", "length_c", "angle_alpha", "angle_beta", "angle_gamma")]
    group = gemmi.find_spacegroup_by_name(gemmi.cif.as_string(
        block.find_value("_symmetry.space_group_name_H-M")))
    if group is None:
        raise ValueError("Unknown space group")
    return params, group.xhm()


def observations(block):
    names = ["index_h", "index_k", "index_l", "F_meas_au", "F_meas_sigma_au",
             "status", "crystal_id", "wavelength_id", "scale_group_code"]
    has_flag = bool(len(block.find_values("_refln.pdbx_r_free_flag")))
    if has_flag:
        names.append("pdbx_r_free_flag")
    status = Counter()
    omitted = Counter()
    seen = set()
    datasets = set()
    codes = {"f": set(), "o": set()}
    kept = []
    for row in block.find("_refln.", names):
        key = tuple(int(row[i]) for i in range(3))
        if key in seen or key == (0, 0, 0):
            raise ValueError("Duplicate or origin reflection")
        seen.add(key)
        datasets.add(tuple(row.str(i) for i in (6, 7, 8)))
        tag = row.str(5)
        status[tag] += 1
        if tag == "x":
            omitted["x"] += 1
            continue
        if tag not in codes:
            raise ValueError(f"Unexpected reflection status {tag!r}")
        f, s = (gemmi.cif.as_number(row[i]) for i in (3, 4))
        if not (math.isfinite(f) and math.isfinite(s) and s > 0):
            omitted["invalid_pair_" + tag] += 1
            continue
        if has_flag:
            codes[tag].add(int(row[9]))
        kept.append((*key, f, s, int(tag == "f")))
    if len(datasets) != 1 or not kept or not all(next(iter(datasets))):
        raise ValueError("Expected one identified reflection dataset")
    if has_flag and (len(codes["f"]) != 1 or not codes["o"] or codes["f"] & codes["o"]):
        raise ValueError("Deposited flags disagree with status")
    return kept, {"raw_status": dict(status), "omitted": dict(omitted),
                  "deposited_codes": {k: sorted(v) for k, v in codes.items()} if has_flag else None}


def project(rows, cell, group):
    mtz = gemmi.Mtz(with_base=True)
    mtz.spacegroup = gemmi.find_spacegroup_by_name(group)
    mtz.set_cell_for_all(gemmi.UnitCell(*cell))
    ds = mtz.add_dataset("observed")
    for name, kind in zip(LABELS, "FQI", strict=True):
        mtz.add_column(name, kind, dataset_id=ds.id)
    table = np.array(rows, dtype=np.float32)
    mtz.set_data(table)
    mtz.update_reso()
    data = mtz.write_to_bytes()
    receipt = extract_mtz_reciprocal_source_observations(
        data, input_labels=LABELS, flag_values=[0, 1], free_value=1)
    if receipt["eligible_hkls_in_source_order"] != [list(r[:3]) for r in rows]:
        raise ValueError("Projection changed HKL order or membership")
    if receipt["free_hkls"] != sorted(list(r[:3]) for r in rows if r[5] == 1):
        raise ValueError("Projection changed free membership")
    by_key = {tuple(r["hkl"]): r for r in receipt["eligible_observations"]}
    for i, row in enumerate(rows):
        record = by_key[row[:3]]
        if (record["f_obs"], record["sigf_obs"], record["flag_value"]) != tuple(table[i, 3:]):
            raise ValueError("Projected measurement changed")
    counts = receipt["counts"]
    _validate_reflection_gates(total_rows=len(rows), eligible_rows=counts["eligible_rows"],
                               free_rows=counts["free_rows"], work_rows=counts["pre_withholding_work_rows"],
                               invalid_flag_rows=0)
    return data, {"sha256": sha256(data).hexdigest(), "bytes": len(data), "counts": counts,
                  "source_order_sha256": receipt["eligible_hkls_in_source_order_sha256"],
                  "free_hkls_sha256": sha256(json.dumps(receipt["free_hkls"],
                                                       separators=(",", ":")).encode()).hexdigest(),
                  "minimum_spacing_angstrom": mtz.resolution_high()}


def prepare(case, cache):
    names = (case + ".cif", case + "-sf.cif")
    model, sf = (checked(cache, n) for n in names)
    if (model.find_value("_entry.id").upper() != case or sf.name.upper() != "R" + case + "SF"
            or context(model) != context(sf)):
        raise ValueError("Inconsistent model/data pair")
    if (gemmi.cif.as_string(model.find_value("_exptl.method")) != "X-RAY DIFFRACTION"
            or len(model.find_values("_diffrn.id")) != 1):
        raise ValueError("Not one X-ray dataset")
    resolution = float(model.find_value("_refine.ls_d_res_high"))
    header = int(model.find_value("_refine.ls_number_reflns_R_free"))
    completeness = float(model.find_value("_reflns.percent_possible_obs"))
    if str(resolution_tier(resolution)) != CONTROLS[case] or not MIN_COMPLETENESS_PERCENT <= completeness <= 100:
        raise ValueError("Wrong tier or completeness")
    rows, summary = observations(sf)
    cell, group = context(sf)
    result = {"pdb_id": case, "tier": CONTROLS[case], "declared_resolution_angstrom": resolution,
              "reported_completeness_percent": completeness, "declared_free": header,
              "pins": {n: PINS[n] for n in names}, "gemmi": gemmi.__version__,
              "source": summary, "space_group": group, "cell": cell, "projection": None,
              "held_out_allowed": False, "execution_ready": False,
              "historical_free_membership_verified": False}
    if case == "3G7M":
        result["role"] = "discrepancy_control"
        return result, None
    data, statistics = project(rows, cell, group)
    if str(resolution_tier(statistics["minimum_spacing_angstrom"])) != CONTROLS[case]:
        raise ValueError("Retained tier disagreement")
    result["projection"] = statistics
    result["role"] = ("development_only" if statistics["counts"]["free_rows"] == header
                      else "discrepancy_control")
    return result, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--case", choices=CONTROLS, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.output:
        for suffix in (".cif", "-sf.cif"):
            checked(args.cache, args.case + suffix)
        print("Verified inputs", args.case, CONTROLS[args.case])
        return
    result, data = prepare(args.case, args.cache)
    args.output.mkdir(exist_ok=False)
    if data:
        path = args.output / "observations.mtz"
        path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError("Persisted projection differs")
    with (args.output / "input.json").open("x") as out:
        json.dump(result, out, allow_nan=False, indent=2)
        out.write("\n")
    print(result["pdb_id"], result["source"], result["projection"])


if __name__ == "__main__":
    main()
