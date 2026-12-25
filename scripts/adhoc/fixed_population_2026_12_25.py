"""Separate fixed-population validation candidate for #1047/#1048/#2112, 2026-12-25.

Read one pinned development input. Default to an offline plan. With --output
run the model-only worker and retain factors, diagnostic scores and evidence
in a fresh private directory. Does not implement or change a U06 channel.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import gemmi
import numpy as np
import scipy
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import observed_reflections_2026_12_24 as audit  # noqa: E402
from adhoc import native_profiles_2026_12_23 as profiles  # noqa: E402
from gemmi_rfactor import r_factor  # noqa: E402
import toolchain  # noqa: E402

PINS = {
    "1SAR": "22d8ee1d0b3233e9067df5b436cfda7ecf844bb1f67d192fb9740bf871edac14",
    "6QX0": "68e69120926696f5c70757d06a6de79dbf47294571b1af3260f8332cc18eac19",
    "9TEU": "dc15a11816eac457f4716f6cec5031ef81e582a0ff6edf395d239aa9116d70f3",
    "6LE5": "85bd4ee2f5f59c8fddf6c3f2947793ed23412c496cc4d3a994571d78d774829a"
}
SOURCES = {
    "mmtbx/model/model.py": "ad3e107fd242d7114d4f5fc39626409a3d993267960a84c2283a8ebb0c4d2680",
    "mmtbx/masks/__init__.py": "5eb2e398983a99193e07e8458529c4b088765b4651965b14f3b01ad9c3fc87ab",
    "cctbx/miller/__init__.py": audit.MODULES["cctbx/miller/__init__.py"],
}


def checked_factors(rows, data, source, atoms):
    if (data["table"] != "wk1995" or data["mask"] != [1.1, 0.9, 3.0] or data["atoms"] != atoms
            or any(not math.isclose(a, b, rel_tol=0, abs_tol=1e-7)
                   for a, b in zip(source.cell.parameters, data["cell"], strict=True))
            or {gemmi.Op(op).wrap().triplet() for op in data["operations"]}
            != {op.wrap().triplet() for op in source.spacegroup.operations()}):
        raise ValueError("Scattering, mask, model or crystal mismatch")
    factors = {}
    for h, k, l, a, b, c, d in data["factors"]:
        idx = audit.key([h, k, l])
        if idx in factors or not all(type(v) in (float, int) and math.isfinite(v) for v in (a, b, c, d)):
            raise ValueError("Duplicate index or invalid factor")
        factors[idx] = complex(a, b), complex(c, d)
    if list(rows) != list(factors):
        raise ValueError("Factor coverage or order differs from the input")
    return factors


def predict(params, s, fc, fm):
    k, b, ks, bs = params
    return k * np.exp(-b * s) * np.abs(fc + ks * np.exp(-bs * s) * fm)


def fit(work, s, fc, fm):
    # All four arguments here contain only work data. The numerical starting
    # values and bounds belong to this prototype, never to a study registry.
    norm = np.linalg.norm(fc)
    if not math.isfinite(norm) or norm <= 0:
        raise ValueError("Degenerate atomic calculation")
    start = float(np.linalg.norm(work) / norm)
    if not math.isfinite(start) or start <= 0:
        raise ValueError("Degenerate work input")
    result = least_squares(lambda p: predict(p, s, fc, fm) - work,
                           [start, 0., 0.3, 40.], x_scale="jac", max_nfev=200,
                           bounds=([0., -100., 0., 0.], np.inf))
    if not result.success or not np.all(np.isfinite(result.x)) or result.x[0] <= 0:
        raise ValueError("Work-only least squares did not converge")
    return result.x.tolist()


def evaluate(rows, factors, cell, sleep=()):
    """Allow an explicit test subset of work only. Real study custody is out of scope."""
    if list(factors) != list(rows):
        raise ValueError("Factor coverage or order mismatch")
    groups = audit.partitions(rows)
    held = [audit.key(x) for x in sleep]
    if len(set(held)) != len(held) or set(held) - groups["work"]:
        raise ValueError("Invalid withheld work subset")
    if held:
        groups["sleep"] = set(held)
        groups["work"] -= groups["sleep"]
    if not all(groups.values()) or sum(map(len, groups.values())) != len(rows):
        raise ValueError("Incomplete partitions")
    amplitude = np.array([r[0] for r in rows.values()], dtype=float)
    s = np.array([cell.calculate_1_d2(h) / 4.0 for h in rows])
    fc, fm = np.array(list(factors.values()), dtype=complex).T
    if not all(np.isfinite(x).all() for x in (amplitude, s, fc, fm)) or np.any(s <= 0):
        raise ValueError("Invalid amplitude, factor or spacing")
    masks = {name: np.array([k in group for k in rows]) for name, group in groups.items()}
    if any(np.abs(amplitude[mask]).sum() == 0 for mask in masks.values()):
        raise ValueError("Zero amplitude denominator")
    active = masks["work"]
    params = fit(amplitude[active], s[active], fc[active], fm[active])
    pred = predict(params, s, fc, fm)
    if not np.isfinite(pred).all():
        raise ValueError("Nonfinite prediction")
    # A second, scalar implementation checks prediction and summation over
    # the actual named keys. It shares the fitted parameters and factors.
    k, b, ks, bs = params
    checked = {}
    for h, (atomic, mask) in factors.items():
        q = 1. / (4. * cell.calculate_d(h) ** 2)
        value = k * math.exp(-b*q) * abs(atomic + ks * math.exp(-bs*q) * mask)
        checked[h] = value
    if not np.allclose(pred, list(checked.values()), rtol=1e-11, atol=1e-10):
        raise ValueError("Scalar prediction disagrees")
    metrics = {}
    for name, keys in groups.items():
        r = r_factor(amplitude, pred, masks[name])
        denom = math.fsum(abs(rows[h][0]) for h in keys)
        scalar = math.fsum(abs(rows[h][0] - checked[h]) for h in keys) / denom
        if not math.isclose(r, scalar, rel_tol=1e-11, abs_tol=1e-12):
            raise ValueError("Scalar R mismatch")
        metrics[name] = {"count": len(keys), "hkl_sha256": audit.fingerprint(sorted(keys)),
                         "r": r, "amplitude_sum": denom}
    return {"parameters": params, "predictions_sha256": audit.fingerprint(pred.tolist()),
            "metrics": metrics}


def challenge(rows, factors, cell, original):
    # Negative control in memory. Keep the same free keys and work rows.
    variant = {h: (f * 2 + 1 if free else f, sigma, free) for h, (f, sigma, free) in rows.items()}
    altered = evaluate(variant, factors, cell)
    if (altered["parameters"] != original["parameters"]
            or altered["predictions_sha256"] != original["predictions_sha256"]
            or altered["metrics"]["work"] != original["metrics"]["work"]
            or altered["metrics"]["free"]["r"] == original["metrics"]["free"]["r"]):
        raise ValueError("Free-amplitude challenge failed")


def summarize(case, rows, previous, result):
    source = previous["populations"]["input"]
    observed = audit.partitions(rows)
    if previous["pdb_id"] != case or previous["populations"]["preserves_input_partitions"] is not False:
        raise ValueError("Wrong native diagnostic")
    restored = {}
    for name, keys in observed.items():
        info = result["metrics"][name]
        if (len(keys) != info["count"] or audit.fingerprint(sorted(keys)) != info["hkl_sha256"]
                or any(info[k] != source[name][k] for k in ("count", "hkl_sha256"))):
            raise ValueError("Scored set differs from input")
        lost = [audit.key(h) for stage in audit.STAGES for h in
                previous["populations"][stage]["removed_since_previous"][name]]
        if len(lost) != len(set(lost)) or set(lost) - keys:
            raise ValueError("Missing or repeated native exclusions")
        remaining = previous["populations"]["returned"][name]
        if (audit.fingerprint(sorted(keys - set(lost))) != remaining["hkl_sha256"]
                or len(keys) - len(lost) != remaining["count"]):
            raise ValueError("Native exclusion replay failed")
        restored[name] = len(lost)
    return {"pdb_id": case, "native_report_sha256": PINS[case],
            "partitions": {n: {k: v[k] for k in ("count", "hkl_sha256")}
                           for n, v in result["metrics"].items()},
            "native_exclusions_included": restored, "sleep_partition": False,
            "registered_channel": False, "study_authorized": False}


def run(directory, meta, files, rows, previous):
    directory.mkdir(mode=0o700, exist_ok=False)
    build = profiles.check_installation(directory)
    prefix = Path(json.loads((directory / "version.json").read_bytes())["version_probe"]["resolved_prefix"])
    for path, pin in SOURCES.items():
        profiles.checked(prefix / profiles.pilot.SITE_PACKAGES / path, pin)
    worker = directory / "model-only"
    worker.mkdir()
    model, = [name for name in files if name != "data.mtz"]
    (worker / model).write_bytes(files[model])
    profiles.write_json(worker / "indices.json", list(rows))
    script = Path(__file__).with_name("fixed_factors_2026_12_25.py")
    toolchain.run_logged([toolchain.phenix("phenix.python"), script, model],
                         directory / "factors.log", cwd=worker, timeout=900).check_returncode()
    profiles.checked(worker / model, previous["artifacts"][model]["sha256"])
    profiles.require_equal(json.loads((worker / "indices.json").read_bytes()), list(rows))
    (directory / "data.mtz").write_bytes(files["data.mtz"])
    profiles.checked(directory / "data.mtz", previous["artifacts"]["data.mtz"]["sha256"])
    source = gemmi.read_mtz_file(str(directory / "data.mtz"))
    raw = json.loads((worker / "factors.json").read_bytes())
    atoms = profiles.atoms(files[model], model[-3:])
    factors = checked_factors(rows, raw, source, len(atoms))
    result = evaluate(rows, factors, source.cell)
    challenge(rows, factors, source.cell, result)
    profiles.write_json(directory / "private.json", result)
    profiles.require_equal(json.loads((directory / "private.json").read_bytes()), result)
    report = summarize(meta["pdb_id"], rows, previous, result)
    report.update({"fit_k_b_ks_bs": result["parameters"],
                   "phenix": build, "scipy": scipy.__version__, "numpy": np.__version__,
                   "gemmi": gemmi.__version__, "model_atoms": len(atoms),
                   "scattering": raw["table"], "mask": raw["mask"],
                   "free_amplitude_challenge_passed": True, "scalar_crosscheck_passed": True,
                   "artifacts": {p: profiles.digest(directory / p) for p in (
                       "model-only/" + model, "model-only/indices.json", "model-only/factors.json",
                       "data.mtz", "private.json")}})
    profiles.write_json(directory / "candidate.json", report)
    profiles.require_equal(json.loads((directory / "candidate.json").read_bytes()), report)
    print("Verified", report["pdb_id"], report["native_exclusions_included"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=PINS, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    meta, files, rows = audit.prepare(args.case, args.cache)
    path = profiles.DATA / "observed_reflections_2026-12-24" / (args.case + ".json")
    previous = json.loads(profiles.checked(path, PINS[args.case]))
    if any(sha256(data).hexdigest() != previous["artifacts"][file]["sha256"]
           for file, data in files.items()):
        raise ValueError("Source file differs from native input")
    print(meta["pdb_id"], len(rows), audit.fingerprint(list(rows)))
    if args.output:
        run(args.output.resolve(), meta, files, rows, previous)


if __name__ == "__main__":
    main()
