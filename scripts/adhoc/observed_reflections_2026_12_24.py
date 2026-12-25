"""Audit four development reflection sets for #1047 and #1048, 2026-12-24.

Read the pinned inputs of the December 23 profile checks. Plan by default.
With --output, retain native arrays, work-only scale input, calculated factors
and a portable report in a fresh private directory. No comparative scores.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import sys

import gemmi
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import native_profiles_2026_12_23 as profiles  # noqa: E402
from phenix_stage3_evaluators import extract_mtz_reciprocal_source_observations  # noqa: E402
from phenix_stage2_profiles import resolution_tier  # noqa: E402
import toolchain  # noqa: E402

INPUTS = {
    "9TEU-fixed.json": "efdf113d6541ef174b81af2069c5cddcf1dfe40a2601a8543971b8d3a5b3325e",
    "6QX0-fixed.json": "076d6a5e05e37e842f8d03d739c620dfddc85b94f1b44c8f2c876bd93a686679",
    "1SAR-fixed.json": "057dca1b809b3c1dd266da934c2acb0d52fc8803304b773a3198fed74dc0783d",
    "6LE5-iso-off.json": "af3a35664f52e19bc97c7348847279b55f77baca3c140c78c1ca82762c53f412"
}
MODULES = {
    "phenix/command_line/model_vs_data.py": "de3d941a786c30725814f417d5ccb4c1ffcaed3cdea717979547f1240406aae1",
    "mmtbx/model_vs_data.py": "fbc4322b14e29a18114110bfd8e2179843a5d90626904cbd8a540d6a4d4123cc",
    "mmtbx/f_model/f_model.py": "f00fd9c7db51c62271cc97213860b1308c9d4cb20612dfd60bd325cff75eaa8a",
    "iotbx/extract_xtal_data.py": "ae19ae6c380fcf4a080897a6820aac9e2b8a49eeabac973c5126b7d793980d5c",
    "cctbx/miller/__init__.py": "c57feb3a1cee7bda6ed1680d18539163da2b682682381ce56dc3d2c6eac9439f",
}
STAGES = ("extracted", "first", "returned")
PARTS = ("work", "free")


def fingerprint(obj):
    return sha256(json.dumps(obj, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def input_rows(data, labels, code):
    source = extract_mtz_reciprocal_source_observations(
        data, input_labels=tuple(labels), flag_values=[0, 1], free_value=code)
    indexed = {tuple(r["hkl"]): (r["f_obs"], r["sigf_obs"], r["flag_value"] == code)
               for r in source["eligible_observations"]}
    ordered = [tuple(k) for k in source["eligible_hkls_in_source_order"]]
    if (len(ordered) != len(indexed) or len(set(ordered)) != len(ordered)
            or {k for k, row in indexed.items() if row[2]} != set(map(tuple, source["free_hkls"]))):
        raise ValueError("Inconsistent source population")
    return {k: indexed[k] for k in ordered}


def prepare(case, cache):
    name, = [n for n in INPUTS if n.startswith(case + "-")]
    ref = json.loads(profiles.checked(profiles.DATA / "native_profiles_2026-12-23" / name, INPUTS[name]))
    model, mtz, labels, code, fmt = profiles.inputs(case, cache)
    for key, raw in (("model." + fmt, model), ("data.mtz", mtz)):
        if sha256(raw).hexdigest() != ref["artifacts"][key]["sha256"]:
            raise ValueError("Profile inputs changed")
    if (ref["pdb_id"] != case or ref["command_arguments"] != profiles.dry_args(fmt, labels, code)
            or ref["tier"] != profiles.CASES[case][1]):
        raise ValueError("Profile binding changed")
    rows = input_rows(mtz, labels, code)
    metadata = {"pdb_id": case, "tier": ref["tier"], "routing_angstrom": ref["d_min_angstrom"],
                "profile": name, "profile_sha256": INPUTS[name], "labels": labels, "free_value": code}
    return metadata, {"model." + fmt: model, "data.mtz": mtz}, rows


def key(values):
    if len(values) != 3 or any(type(i) is not int for i in values):
        raise ValueError("Invalid Miller index")
    return tuple(values)


def partitions(rows):
    return {part: {k for k, v in rows.items() if v[2] is free}
            for part, free in zip(PARTS, (False, True), strict=True)}


def population(rows, cell):
    parts = partitions(rows)
    if not all(parts.values()) or sum(map(len, parts.values())) != len(rows):
        raise ValueError("Expected work and free observations")
    spacings = [(cell.calculate_d(k), k) for k in rows]
    if any(not math.isfinite(d) or d <= 0 for d, _ in spacings):
        raise ValueError("Invalid spacing")
    d, k = min(spacings)
    result = {"rows": len(rows), "minimum_angstrom": round(d, 8), "limiting_hkl": list(k),
              "tier": resolution_tier(d), "below_water_boundary": d < 0.9,
              "observations_sha256": fingerprint([[*h, *rows[h]] for h in sorted(rows)])}
    for name, keys in parts.items():
        result[name] = {"count": len(keys), "hkl_sha256": fingerprint(sorted(keys)),
                        "zero_f": sum(rows[k][0] == 0 for k in keys)}
    return result


def check_stage(records, previous, allow_scale=False):
    found = {}
    factor = None if allow_scale else 1.0
    tolerance = 1e-12 if allow_scale else 0.0
    for h, k, l, f, sigma, free in records:
        idx = key([h, k, l])
        if idx in found or idx not in previous:
            raise ValueError("Duplicate or unexpected native HKL")
        if (type(free) is not bool or any(type(x) not in (float, int) or not math.isfinite(x)
                                        for x in (f, sigma)) or sigma <= 0 or free is not previous[idx][2]):
            raise ValueError("Invalid observation or changed partition")
        old_f, old_sigma, _ = previous[idx]
        if factor is None:
            factor = sigma / old_sigma
        if (not math.isfinite(factor) or factor <= 0
                or not math.isclose(sigma, factor * old_sigma, rel_tol=tolerance)
                or not math.isclose(f, factor * old_f, rel_tol=tolerance)):
            raise ValueError("Native amplitude or sigma changed outside a common scale")
        found[idx] = (f, sigma, free)
    if not found:
        raise ValueError("No native observations")
    return found, factor


def differences(before, after):
    removed = before.keys() - after.keys()
    return {p: [list(k) for k in sorted(keys & removed)] for p, keys in partitions(before).items()}


def compare(rows, trace, cell, args, free):
    if (trace["source_sha256"] != MODULES["mmtbx/model_vs_data.py"] or trace["arguments"] != args
            or trace["scattering"] != "wk1995" or type(trace["free_value"]) is not int
            or trace["free_value"] != free or set(trace["stages"]) != set(STAGES)
            or type(trace["second_block"]) is not bool):
        raise ValueError("Wrong native input, code, build or channel")
    output = {"input": population(rows, cell)}
    previous = rows
    for stage in STAGES:
        current, factor = check_stage(trace["stages"][stage], previous, allow_scale=stage != "extracted")
        if stage == "returned" and not trace["second_block"] and previous != current:
            raise ValueError("Returned model differs without a second block")
        output[stage] = population(current, cell) | {"scale_from_previous": factor,
                                                   "removed_since_previous": differences(previous, current)}
        previous = current
    output["second_block"] = trace["second_block"]
    output["preserves_input_partitions"] = rows.keys() == previous.keys()
    return output


def check_log(log, output, code):
    # The second block (if present) also reports a loss relative to extraction.
    count = output["extracted"]["rows"]
    blocks = ["first", "returned"] if output["second_block"] else ["first"]
    losses = [str(count - output[b]["rows"]) for b in blocks]
    if (re.findall(r"^  flag value: (\d+)$", log, re.MULTILINE) != [str(code)]
            or re.findall(r"^  Number of Miller indices: (\d+)$", log, re.MULTILINE) != [str(count)]
            or re.findall(r"^  Number of F-obs outliers: (\d+)$", log, re.MULTILINE) != losses):
        raise ValueError("Native log disagrees with observed arrays")


def require_input_domain(rows, stages, calculated):
    """Necessary coverage check on pre-sleep inputs. No authority to score."""
    expected = partitions(rows)
    previous = rows
    for name in STAGES:
        current, _ = check_stage(stages[name], previous, allow_scale=name != "extracted")
        if partitions(current) != expected:
            raise ValueError(f"Native {name} work/free HKLs differ from the input")
        previous = current
    indices = [key(h) for h in calculated]
    if len(indices) != len(set(indices)) or rows.keys() - set(indices):
        raise ValueError("Calculated array lacks unique coverage of input HKLs")


def scale_projection(source, rows, dest):
    # Only pre-sleep work observations go in the scale-to file.
    # Preserve input order. Keep zero amplitudes, even if the CLI omits them.
    selected = [[*k, f, s] for k, (f, s, free) in rows.items() if not free]
    mtz = gemmi.Mtz(with_base=True)
    mtz.spacegroup = source.spacegroup
    mtz.set_cell_for_all(source.cell)
    ds = mtz.add_dataset("work")
    for label, kind in (("F", "F"), ("SIGF", "Q")):
        mtz.add_column(label, kind, dataset_id=ds.id)
    mtz.set_data(np.array(selected, dtype=np.float32))
    mtz.update_reso()
    mtz.write_to_file(str(dest))
    check_projection(source, rows, gemmi.read_mtz_file(str(dest)))
    return fingerprint(selected)


def check_projection(source, rows, projected):
    if (projected.column_labels() != ["H", "K", "L", "F", "SIGF"]
            or [c.type for c in projected.columns] != list("HHHFQ")
            or projected.spacegroup.xhm() != source.spacegroup.xhm()
            or projected.cell.parameters != source.cell.parameters
            or projected.array.tolist() != [[*k, f, s] for k, (f, s, free) in rows.items() if not free]):
        raise ValueError("Scale input differs from ordered work rows")


def scaling_points(rows, log):
    counts = re.findall(r"^Calculating scale factors using (\d+) points\.\.\.$", log, re.MULTILINE)
    work = [f for f, _, free in rows.values() if not free]
    if len(counts) != 1 or not 0 < int(counts[0]) <= len(work):
        raise ValueError("Missing, ambiguous or impossible scale count")
    return {"log_points": int(counts[0]), "positive_work_amplitudes": sum(f > 0 for f in work)}


def fc_coverage(rows, indices, amplitudes):
    seen = set()
    for raw, fc in zip(indices, amplitudes, strict=True):
        idx = key(raw)
        if idx in seen or not math.isfinite(fc) or fc < 0:
            raise ValueError("Invalid or duplicated calculated reflection")
        seen.add(idx)
    missing = differences(rows, dict.fromkeys(seen))
    return {"calculated": len(seen), "outside_eligible": len(seen - rows.keys()),
            "missing": missing, "covers_input": not any(missing.values())}


def native_args(model, labels):
    return [model, "data.mtz", "f_obs_label=" + ",".join(labels[:2]),
            "r_free_flags_label=" + labels[2], "scattering_table=wk1995"]


def gemmi_args(model, d_min):
    # Include a small resolution margin for FFT grid coverage. Check the
    # actual HKL set afterwards. No raw or rescaled R value is calculated.
    return ["sfcalc", f"--dmin={d_min - 0.001:.8f}", "--radii-set=cctbx",
            "--r-probe=1.1", "--r-shrink=0.9", "--sigma-cutoff=0", "--scale-to=work.mtz:F:SIGF",
            "--to-mtz=calc.mtz", model]


def run(directory, meta, files, rows):
    directory.mkdir(mode=0o700, exist_ok=False)
    build = profiles.check_installation(directory)
    prefix = Path(json.loads((directory / "version.json").read_bytes())["version_probe"]["resolved_prefix"])
    for path, identity in MODULES.items():
        profiles.checked(prefix / profiles.pilot.SITE_PACKAGES / path, identity)
    cli = toolchain.gemmi_executable()
    version = toolchain.run_capture([cli, "--version"], cwd=directory, timeout=30)
    version.check_returncode()
    if version.stdout.strip() != "gemmi " + toolchain.GEMMI_VERSION:
        raise ValueError("Unexpected Gemmi CLI")
    for name, data in files.items():
        (directory / name).write_bytes(data)
    model, = [k for k in files if k.startswith("model.")]
    source = gemmi.read_mtz_file(str(directory / "data.mtz"))
    args = native_args(model, meta["labels"])
    child = Path(__file__).with_name("read_model_vs_data_2026_12_24.py")
    toolchain.run_logged([toolchain.phenix("phenix.python"), child, *args],
                         directory / "native.log", cwd=directory, timeout=900).check_returncode()
    trace = json.loads((directory / "native.json").read_bytes())
    results = compare(rows, trace, source.cell, args, meta["free_value"])
    check_log((directory / "native.log").read_text(), results, meta["free_value"])
    scale_hash = scale_projection(source, rows, directory / "work.mtz")
    gargs = gemmi_args(model, results["input"]["minimum_angstrom"])
    toolchain.run_logged([cli, *gargs], directory / "sfcalc.log", cwd=directory, timeout=900).check_returncode()
    calc = gemmi.read_mtz_file(str(directory / "calc.mtz"))
    if (calc.column_labels().count("FC") != 1 or calc.column_with_label("FC").type != "F"
            or calc.spacegroup.xhm() != source.spacegroup.xhm()
            or calc.cell.parameters != source.cell.parameters):
        raise ValueError("Unexpected calculated array")
    indices = calc.make_miller_array()
    if not np.array_equal(calc.array[:, :3], indices):
        raise ValueError("Nonintegral calculated HKLs")
    coverage = fc_coverage(rows, indices.tolist(), calc.column_with_label("FC").array)
    coverage.update(scaling_points(rows, (directory / "sfcalc.log").read_text()))
    check_projection(source, rows, gemmi.read_mtz_file(str(directory / "work.mtz")))
    for name, data in files.items():
        profiles.checked(directory / name, sha256(data).hexdigest())
    artifacts = {k: profiles.digest(directory / k)
                 for k in [*files, "native.json", "native.log", "work.mtz", "calc.mtz", "sfcalc.log", "version.json"]}
    record = meta | {"phenix": build, "gemmi_python": gemmi.__version__,
                     "gemmi_cli": version.stdout.strip(), "gemmi_binary_sha256": profiles.digest(cli)["sha256"],
                     "phenix_args": args, "gemmi_args": gargs, "artifacts": artifacts,
                     "model_vs_data_sha256": trace["source_sha256"],
                     "populations": results, "work_projection_sha256": scale_hash,
                     "gemmi_coverage": coverage, "comparison_authorized": False}
    profiles.write_json(directory / "record.json", record)
    profiles.require_equal(json.loads((directory / "record.json").read_bytes()), record)
    print("Recorded", meta["pdb_id"], profiles.digest(directory / "record.json"))
    return trace["stages"], indices.tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=profiles.CASES, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--require-input-domain", action="store_true",
                        help="after saving evidence, fail if any eligible input index is missing")
    args = parser.parse_args()
    if args.require_input_domain and not args.output:
        parser.error("--require-input-domain requires --output")
    data = prepare(args.case, args.cache)
    print(data[0], len(data[-1]))
    if args.output:
        stages, calculated = run(args.output.resolve(), *data)
        try:
            require_input_domain(data[-1], stages, calculated)
        except ValueError as exc:
            print("Population mismatch:", exc)
            if args.require_input_domain:
                raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
