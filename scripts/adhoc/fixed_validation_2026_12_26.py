"""Offline independent factor and work-fit checks for #2112, #1047 and #1048.

Implements ref/research/fixed_validation_plan_2026-12-26.md (26 December 2026).
Inputs are one retained candidate bundle and its two published receipts. The
default checks identity only. --output creates a private attempt directory
with a portable report.json and private diagnostic detail in diagnostics.json.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import sys
import time

import gemmi
import numpy as np
import scipy
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import fixed_population_2026_12_25 as candidate  # noqa: E402
from adhoc import observed_reflections_2026_12_24 as audit  # noqa: E402
from adhoc.native_profiles_2026_12_23 import DATA, checked  # noqa: E402

# Byte pins of the published candidate receipts at 09006d97d.
PINS = {
    "1SAR": "e00eecdcbb0fba793edb45ab5b442250177d6aa58b1621daf80e3aa3bbe60a6c",
    "6QX0": "63779cdde19276ea4fce0b9e91398fbe9d8fde9bbfcff79b80415d5c69d7a114",
    "9TEU": "21f24c4d79813c651debc661e18589de86d58d87930cf991a8568682c808d6d7",
    "6LE5": "ae66f92085d8ee4804a0f1042edadc6cdd9b3f7b392080ebce0831403e0d0f44",
}
PLAN_SHA256 = "2ce0e9654f23114978a521106e83c549c07599e6515fba1dacac60d9f02b1905"
VARIANTS = {
    "original": (0.3, 40., 0.),
    "low_start": (0.1, 5., 0.),
    "high_start": (0.6, 100., 0.),
    "positive_bound": (0.3, 40., 10.),
}
COMPARISONS = {
    "atomic_long": ("long", None),
    "atomic_short": ("short", None),
    "mask_long_0.6": ("long", 0.6),
    "mask_long_0.4": ("long", 0.4),
}


@dataclass
class Inputs:
    structure: gemmi.Structure
    cell: gemmi.UnitCell
    work: dict  # HKL to amplitude, in eligible MTZ row order
    factors: dict  # All saved factors, including free, for the cutoff check
    original: list


def index_summary(keys):
    return {"count": len(keys), "hkl_sha256": audit.fingerprint(keys)}


def check_crystal(structure, source, atoms):
    if len(structure) != 1 or structure[0].count_atom_sites() != atoms:
        raise ValueError("Model count or atom count differs")
    group = structure.find_spacegroup()
    if group is None or source.spacegroup is None or group.operations() != source.spacegroup.operations():
        raise ValueError("Model and MTZ symmetry operations differ")
    # The retained worker checked the same cell to 1e-7. Both readers use
    # the serialized decimal cell. Allow only parsing roundoff in lengths
    # (angstroms) and angles (degrees), with no relative cell rescaling.
    if not np.allclose(structure.cell.parameters, source.cell.parameters, atol=1e-7, rtol=0):
        raise ValueError("Model and MTZ cell parameters differ")
    # Direct summation takes its symmetry mates from the cell. Do not expand
    # the coordinates. A strict NCS image would change the summation domain.
    structure.setup_cell_images()
    if len(structure.cell.images) != len(group.operations()) - 1:
        raise ValueError("Model cell images differ from crystallographic symmetry")


def preflight(case, bundle, report):
    pin = PINS[case]
    published = checked(DATA / "fixed_population_2026-12-25" / f"{case}.json", pin)
    if (bundle / "candidate.json").read_bytes() != published:
        raise ValueError("Bundle candidate.json differs from its pinned receipt")
    receipt = json.loads(published)
    native_pin = candidate.PINS[case]
    native = json.loads(checked(DATA / "observed_reflections_2026-12-24" / f"{case}.json", native_pin))
    if receipt["pdb_id"] != case or native["pdb_id"] != case or receipt["native_report_sha256"] != native_pin:
        raise ValueError("Candidate and source receipts differ")
    if (gemmi.__version__ != "0.7.5" or sys.version_info[:2] != (3, 12)
            or any(receipt[k] != report["versions"][k] for k in ("gemmi", "numpy", "scipy"))):
        raise ValueError("Python or numerical libraries differ from the fixed environment")
    artifacts = receipt["artifacts"]
    model, = [p for p in ("model-only/model.pdb", "model-only/model.cif") if p in artifacts]
    files = {}
    report["artifacts"] = {}
    for name in (model, "data.mtz", "model-only/indices.json", "model-only/factors.json"):
        files[name] = checked(bundle / name, artifacts[name]["sha256"])
        if len(files[name]) != artifacts[name]["bytes"]:
            raise ValueError("Artifact byte count differs")
        report["artifacts"][name] = artifacts[name]
    if any(artifacts[k] != native["artifacts"][Path(k).name] for k in (model, "data.mtz")):
        raise ValueError("Candidate and source artifact identities differ")

    rows = audit.input_rows(files["data.mtz"], native["labels"], native["free_value"])
    if [audit.key(h) for h in json.loads(files["model-only/indices.json"])] != list(rows):
        raise ValueError("Ordered index list differs from MTZ")
    parts = {p: index_summary(sorted(keys)) for p, keys in audit.partitions(rows).items()}
    for name, summary in parts.items():
        expected = native["populations"]["input"][name]
        if (not summary["count"] or summary != receipt["partitions"][name]
                or any(expected[k] != v for k, v in summary.items())):
            raise ValueError("Work or free membership differs from receipt")

    report.update(partitions=parts, eligible_order_sha256=audit.fingerprint(list(rows)))
    source = gemmi.read_mtz_file(str(bundle / "data.mtz"), with_data=False)
    checked(bundle / "data.mtz", artifacts["data.mtz"]["sha256"])
    fmt = gemmi.CoorFormat.Pdb if model.endswith(".pdb") else gemmi.CoorFormat.Mmcif
    structure = gemmi.read_structure_string(files[model], format=fmt)
    check_crystal(structure, source, receipt["model_atoms"])
    factors = candidate.checked_factors(rows, json.loads(files["model-only/factors.json"]),
                                        source, receipt["model_atoms"])
    work = {h: f for h, (f, _, free) in rows.items() if not free}
    report.update(work_order_sha256=audit.fingerprint(list(work)), model_atoms=receipt["model_atoms"],
                  space_group=source.spacegroup.xhm(), cell_images=len(structure.cell.images))
    return Inputs(structure, source.cell, work, factors, receipt["fit_k_b_ks_bs"])


def sample_work(cell, work):
    subsets = {"long": [], "short": []}
    for h in work:
        d = cell.calculate_d(h)
        if not math.isfinite(d) or d <= 0:
            raise ValueError("Invalid work spacing")
        subsets["long" if d >= 3. else "short"].append((cell.calculate_1_d2(h), h))
    samples = {}
    for name, subset in subsets.items():
        ordered = [h for _, h in sorted(subset)]
        samples[name] = (ordered if len(ordered) <= 32 else
                         [ordered[i * (len(ordered) - 1) // 31] for i in range(32)])
    return samples


def mask_cutoff(cell, factors):
    counts = {s: {"count": 0, "nonzero": 0} for s in ("long", "short")}
    for h, (_, mask) in factors.items():
        subset = counts["long" if cell.calculate_d(h) >= 3. else "short"]
        subset["count"] += 1
        subset["nonzero"] += mask != 0j
    short = counts["short"]
    counts["all_short_zero"] = short["nonzero"] == 0 if short["count"] else None
    return counts


def atomic_factors(structure, keys):
    calc = gemmi.StructureFactorCalculatorX(structure.cell)
    return [calc.calculate_sf_from_model(structure[0], h) for h in keys]


def grid_factors(grid, keys):
    # A full XYZ transform uses periodic indexing. Exclude both Nyquist
    # faces on even axes, where opposite signed frequencies coincide.
    if any(2 * abs(i) >= n for h in keys for i, n in zip(h, grid.shape, strict=True)):
        raise ValueError("Sample outside the unaliased reciprocal grid")
    reciprocal = gemmi.transform_map_to_f_phi(grid, half_l=False, use_scale=True)
    return reciprocal.get_value_by_hkl(np.asarray(keys, dtype=np.int32))


def mask_factors(structure, keys, spacing):
    grid = gemmi.FloatGrid()
    grid.spacegroup = structure.find_spacegroup()
    grid.set_unit_cell(structure.cell)
    grid.set_size_from_spacing(spacing, gemmi.GridSizeRounding.Up)
    masker = gemmi.SolventMasker(gemmi.AtomicRadiiSet.Cctbx)
    masker.rprobe = 1.1
    masker.rshrink = 0.9
    masker.island_min_volume = 0.
    masker.put_mask_on_float_grid(grid, structure[0])
    info = {"shape": grid.shape, "plane_spacing_angstrom": grid.spacing,
            "ignore_hydrogen": masker.ignore_hydrogen,
            "ignore_zero_occupancy_atoms": masker.ignore_zero_occupancy_atoms,
            "use_atom_occupancy": masker.use_atom_occupancy}
    return grid_factors(grid, keys), info


def relative_difference(values, saved):
    values, saved = np.asarray(values), np.asarray(saved)
    if values.shape != saved.shape or not all(np.isfinite(x).all() for x in (values, saved)):
        raise ValueError("Invalid comparison arrays")
    denominator = np.linalg.norm(saved)
    if not math.isfinite(denominator):
        raise ValueError("Nonfinite reference norm")
    if denominator == 0:
        return None
    value = float(np.linalg.norm(values - saved) / denominator)
    if not math.isfinite(value):
        raise ValueError("Nonfinite relative difference")
    return value


def compare_factors(inputs, report, private, checkpoint):
    samples = sample_work(inputs.cell, inputs.work)
    report["saved_mask_cutoff"] = mask_cutoff(inputs.cell, inputs.factors)
    private["sampled_factors"] = {}
    for name, (subset, spacing) in COMPARISONS.items():
        checkpoint(name)
        keys = samples[subset]
        entry = report["comparisons"][name]
        entry.update(index_summary(keys))
        if not keys:
            entry.update(status="unavailable", reason="empty_subset", relative_difference=None)
            continue
        if spacing is None:
            values = atomic_factors(inputs.structure, keys)
        else:
            values, entry["grid"] = mask_factors(inputs.structure, keys, spacing)
        saved = [inputs.factors[h][0 if spacing is None else 1] for h in keys]
        value = relative_difference(np.asarray(values, dtype=complex), saved)
        private["sampled_factors"][name] = [
            [*h, float(v.real), float(v.imag)] for h, v in zip(keys, values, strict=True)]
        entry.update(relative_difference=value, status="ok" if value is not None else "unavailable")
        if value is None:
            entry["reason"] = "zero_saved_norm"


def fit_work(inputs, report, private, checkpoint):
    # These four contiguous arrays match candidate.evaluate's work masks,
    # including the MTZ order and zeros. Free amplitudes are absent from Inputs.
    work = np.array(list(inputs.work.values()), dtype=float)
    s = np.array([inputs.cell.calculate_1_d2(h) / 4. for h in inputs.work])
    fc = np.array([inputs.factors[h][0] for h in inputs.work], dtype=complex)
    fm = np.array([inputs.factors[h][1] for h in inputs.work], dtype=complex)
    private["work_fits"] = {}
    for name, (ks, bs, lower) in VARIANTS.items():
        checkpoint(name)
        entry = report["fits"][name]
        detail = private["work_fits"][name] = {}
        if name == "original":
            params = candidate.fit(work, s, fc, fm)
        else:
            initial = [float(np.linalg.norm(work) / np.linalg.norm(fc)), 0., ks, bs]
            result = least_squares(lambda p: candidate.predict(p, s, fc, fm) - work,
                                   initial, x_scale="jac", max_nfev=200,
                                   bounds=([0., -100., 0., lower], np.inf))
            detail.update(solver_status=result.status, evaluations=result.nfev)
            if not result.success:
                if np.isfinite(result.x).all():
                    detail["last_parameters"] = result.x.tolist()
                raise ValueError(result.message)
            params = result.x.tolist()
        pred = candidate.predict(params, s, fc, fm)
        ss = float(np.sum(np.square(pred - work)))
        if (not np.isfinite(params).all() or params[0] <= 0 or not np.isfinite(pred).all()
                or not math.isfinite(ss)):
            raise ValueError("Invalid work fit or prediction")
        detail["work_sum_squares"] = ss
        entry.update(fit_k_b_ks_bs=params, solvent_b_below_0_001=params[3] < 0.001)
        if name == "original":
            baseline, baseline_ss = pred, ss
            entry["reproduces_candidate"] = bool(np.allclose(params, inputs.original, rtol=1e-6, atol=1e-6))
            if not entry["reproduces_candidate"]:
                raise ValueError("Original fit failed parameter reproduction")
        ratio = ss / baseline_ss if baseline_ss else None
        if ratio is not None and not math.isfinite(ratio):
            raise ValueError("Nonfinite work sum of squares ratio")
        entry.update(status="ok", relative_work_prediction_change=relative_difference(pred, baseline),
                     work_sum_squares_ratio=ratio)
        if entry["relative_work_prediction_change"] is None:
            entry["prediction_change_unavailable"] = "zero_baseline_prediction_norm"
        if baseline_ss == 0:
            entry["ratio_unavailable"] = "zero_baseline_sum_squares"


def write_json(path, obj):
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    pending.replace(path)


def run(case, bundle, output):
    started = time.monotonic()
    if output is not None:
        try:
            output.mkdir(mode=0o700, exist_ok=False)
        except OSError as exc:
            print(f"Cannot create a fresh output directory ({type(exc).__name__})", file=sys.stderr)
            return False
    report = {
        "case": case, "status": "running", "stage": "preflight",
        "plan_sha256": PLAN_SHA256, "candidate_sha256": PINS[case],
        "native_report_sha256": candidate.PINS[case],
        "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "solver_module_sha256": sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        "versions": {"python": platform.python_version(), "architecture": platform.machine(),
                     "gemmi": gemmi.__version__, "numpy": np.__version__, "scipy": scipy.__version__},
    }
    private = {}

    def checkpoint(stage):
        report["stage"] = stage
        if output is not None:
            write_json(output / "diagnostics.json", private)
            write_json(output / "report.json", report)

    try:
        checkpoint("preflight")
        inputs = preflight(case, bundle, report)
        if output is not None:
            report["comparisons"] = {k: {"status": "not_run"} for k in COMPARISONS}
            report["fits"] = {k: {"status": "not_run", "start_ks_bs": [ks, bs], "lower_bs": lower}
                              for k, (ks, bs, lower) in VARIANTS.items()}
            checkpoint("sampling")
            compare_factors(inputs, report, private, checkpoint)
            checkpoint("work_arrays")
            fit_work(inputs, report, private, checkpoint)
        report["status"] = "complete" if output is not None else "checked"
        checkpoint("finished")
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status="failed", error_type=type(exc).__name__)
        for section in ("comparisons", "fits"):
            if report["stage"] in report.get(section, {}):
                report[section][report["stage"]]["status"] = "failed"
        private["failure"] = str(exc)
        checkpoint(report["stage"])
        if output is None:
            print(f"Preflight failed ({type(exc).__name__})", exc, file=sys.stderr)
    summary = f"{case} {report['status']}"
    if report["status"] == "failed":
        summary += f" at {report['stage']} ({report['error_type']})"
    elif "partitions" in report:
        summary += " " + ", ".join(f"{v['count']} {k}" for k, v in report["partitions"].items())
    print(f"{summary} in {time.monotonic() - started:.3f} s")
    return report["status"] != "failed"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=PINS, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, help="run the frozen checks in a fresh directory")
    args = parser.parse_args(argv)
    return 0 if run(args.case, args.bundle, args.output) else 1


if __name__ == "__main__":
    raise SystemExit(main())
