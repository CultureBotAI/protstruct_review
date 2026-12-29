"""Work-only development check for #2154, #2112, #1047 and #1048.

Implements ref/research/solver_stability_plan_2026-12-28.md. Read the four
archived second-pass bundles with --plan. After registration, --run CASE
retains every scheduled attempt in a fresh private case directory.
"""
import argparse
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import platform
import sys

import numpy as np
from scipy.optimize import least_squares, minimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from adhoc import fixed_validation_2026_12_26 as prior  # noqa: E402

RECEIPTS = {
    "1SAR": "9095ff601ba665430f530d4701b0d44b150d18f5b413584fba469cd60dd72d5f",
    "6QX0": "7ee0d417368eb07a9cc1d2ea7038b26d58d2590f0f4121917f7ad1f12d7bf8e6",
    "9TEU": "1f501bd5c63d5037bd07ff5137467b7bbc5beef3d035d81b69a712a29a621b28",
    "6LE5": "73f2acf9a7cb8dd4984066f5bcab85fcd9dbeeb8c63fbc8d1aa578c6c5c78f89",
}
STARTS = ((0.3, 40.), (0.1, 5.), (0.6, 100.), (0.1, 100.), (0.6, 5.))
METHODS = ("joint_trf", "profile_lbfgsb")
LOW = np.array([-100., 0., 0.])  # B, solvent scale, solvent B
HIGH = np.array([200., 2., 300.])
THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS")
PLAN = ROOT / "ref/research/solver_stability_plan_2026-12-28.md"
PLAN_SHA256 = "9e6cfa063d6254081d47ef080200dcacc045d11a51c6ae48998c5655064f7492"


def context():
    threads = {key: os.environ.get(key) for key in THREADS}
    if any(value != "1" for value in threads.values()):
        raise ValueError("Set each registered thread limit to 1 before launching Python")
    sources = [Path(__file__), Path(prior.__file__), Path(prior.candidate.__file__),
               Path(prior.audit.__file__), Path(prior.audit.profiles.__file__),
               ROOT / "scripts/phenix_stage3_evaluators.py", ROOT / "scripts/t03_reflection_retention.py",
               PLAN, ROOT / "uv.lock"]
    digests = {}
    for source in sources:
        path = source.resolve()
        digests[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    if digests[PLAN.relative_to(ROOT).as_posix()] != PLAN_SHA256:
        raise ValueError("Preregistration bytes changed")
    return {
        "sha256": digests,
        "versions": {"python": platform.python_version(), "architecture": platform.machine(),
                     "gemmi": prior.gemmi.__version__, "numpy": np.__version__, "scipy": prior.scipy.__version__},
        "executable": sys.executable, "platform": platform.platform(), "threads": threads,
        "launch": {key: os.environ.get(key) for key in ("PATH", "LC_ALL", "PYTHONHASHSEED")},
    }


def preflight(case, bundles, versions):
    pin = RECEIPTS[case]
    old = json.loads(prior.checked(prior.DATA / "fixed_validation_2026-12-27" / f"{case}.json", pin))
    prior.checked(Path(prior.__file__), old["driver_sha256"])
    prior.checked(Path(prior.candidate.__file__), old["solver_module_sha256"])
    identity = {"versions": versions, "validation_sha256": pin, "candidate_sha256": prior.PINS[case],
                "native_report_sha256": prior.candidate.PINS[case]}
    inputs = prior.preflight(case, bundles / f"{case}-c2", identity)
    for key in ("candidate_sha256", "native_report_sha256", "artifacts", "partitions",
                "eligible_order_sha256", "work_order_sha256"):
        if identity[key] != old[key]:
            raise ValueError(f"{case} differs from the independent check at {key}")
    return identity, inputs


class Work:
    """Only ordered work amplitudes, reciprocal spacings and their archived factors."""

    def __init__(self, inputs):
        self.y = np.array(list(inputs.work.values()), dtype=float)
        s = np.array([inputs.cell.calculate_1_d2(h) / 4 for h in inputs.work])
        atomic, mask = np.array([inputs.factors[h] for h in inputs.work], dtype=complex).T
        self.factors = (s, atomic, mask)
        if not all(np.isfinite(v).all() for v in (self.y, *self.factors)) or np.any(s <= 0):
            raise ValueError("Invalid work arrays")
        self.norm = float(np.linalg.norm(self.y))
        atomic_norm = float(np.linalg.norm(atomic))
        if not (0 < self.norm < np.inf and 0 < atomic_norm < np.inf):
            raise ValueError("Degenerate work or atomic norm")
        self.scale0 = self.norm / atomic_norm
        self.scale_cap = 100 * self.scale0
        if not 0 < self.scale_cap < np.inf:
            raise ValueError("Invalid scale bound")

    def predict(self, params):
        return prior.candidate.predict(params, *self.factors)

    def profile(self, shape):
        unit = self.predict((1., *shape))
        denominator = float(unit @ unit)
        if not 0 < denominator < np.inf:
            raise ValueError("Degenerate unit-scale work prediction")
        coefficient = (self.y @ unit) / denominator
        if not np.isfinite(coefficient):
            raise ValueError("Nonfinite profiled scale")
        scale = np.clip(coefficient, 0., self.scale_cap)
        return scale, unit

    def objective(self, fraction):
        k, unit = self.profile(LOW + fraction * (HIGH - LOW))
        residual = (k * unit - self.y) / self.norm
        return float(residual @ residual)


def schedule():
    return [{"repeat": repeat, "solver": solver, "start_ks_bs": list(start), "status": "not_run"}
            for repeat in (1, 2) for solver in METHODS for start in STARTS]


def fit(work, row):
    start = np.array([0., *row["start_ks_bs"]])
    if row["solver"] == "joint_trf":
        row["initial_scale"] = work.scale0
        result = least_squares(lambda p: (work.predict(p) - work.y) / work.norm,
                               [work.scale0, *start], bounds=([0., *LOW], [work.scale_cap, *HIGH]),
                               method="trf", x_scale="jac", ftol=1e-12, xtol=1e-12, gtol=1e-12, max_nfev=400)
    elif row["solver"] == "profile_lbfgsb":
        row["initial_scale"] = float(work.profile(start)[0])
        result = minimize(work.objective, (start - LOW) / (HIGH - LOW), method="L-BFGS-B",
                          jac="3-point", bounds=[(0., 1.)] * 3,
                          options={"ftol": 1e-14, "gtol": 1e-8, "maxiter": 400, "maxfun": 4096, "maxls": 40})
    else:
        raise ValueError("Unknown scheduled solver")
    row.update(code=int(result.status), message=str(result.message), nfev=int(result.nfev),
               solver_success=bool(result.success))
    row["endpoint"] = [float(v) if np.isfinite(v) else str(v) for v in result.x]
    if not np.isfinite(result.x).all():
        raise ValueError("Nonfinite solver endpoint")
    if row["solver"] == "joint_trf":
        params = result.x
    else:
        shape = LOW + result.x * (HIGH - LOW)
        params = np.r_[work.profile(shape)[0], shape]
    row["fit_k_b_ks_bs"] = params.tolist()
    if not (0 < params[0] <= work.scale_cap and (params[1:] >= LOW).all() and (params[1:] <= HIGH).all()):
        raise ValueError("Invalid fitted parameters")
    pred = work.predict(params)
    residual = pred - work.y
    sse = float(residual @ residual)
    objective = (sse / work.norm) / work.norm
    if not np.isfinite(sse) or not np.isfinite(objective):
        raise ValueError("Invalid work objective")
    row.update(work_sse=sse, objective=objective,
               prediction_sha256=sha256(pred.astype("<f8").tobytes()).hexdigest())
    if not result.success:
        raise ValueError("Solver did not converge")
    return pred


def consensus(rows, predictions, norm, archived_objective):
    """Compare all repeats and all near-best pairs in full work prediction space."""
    expected = schedule()
    for row, slot in zip(rows, expected, strict=True):
        if row["status"] != "ok" or any(row[k] != slot[k] for k in ("repeat", "solver", "start_ks_bs")):
            raise ValueError("Incomplete attempt schedule")
    objectives = np.array([row["objective"] for row in rows])
    if not np.isfinite(objectives).all() or not np.isfinite(archived_objective):
        raise ValueError("Invalid objective")
    best = float(objectives.min())
    tolerance = 1e-10 + 1e-7 * best
    near = np.flatnonzero(objectives <= best + tolerance).tolist()
    errors = []
    repeat_width = len(rows) // 2
    for i in range(repeat_width):
        j = i + repeat_width
        delta = abs(objectives[i] - objectives[j])
        distance = float(np.linalg.norm(predictions[i] - predictions[j]) / norm)
        if not np.isfinite(distance):
            raise ValueError("Invalid repeat prediction distance")
        rows[j].update(repeat_objective_delta=float(delta), repeat_prediction_distance=distance)
        if delta > 1e-12 + 1e-10 * min(objectives[i], objectives[j]) or distance > 1e-10:
            errors.append(f"repeat {i}/{j}")
    for repeat in (1, 2):
        for method in METHODS:
            if sum(rows[i]["solver"] == method and rows[i]["repeat"] == repeat for i in near) < 2:
                errors.append(f"fewer than two near-best starts for {method} repeat {repeat}")
    worst, pair = None, None
    for i, j in combinations(near, 2):
        distance = float(np.linalg.norm(predictions[i] - predictions[j]) / norm)
        if not np.isfinite(distance):
            raise ValueError("Invalid work prediction distance")
        if worst is None or distance > worst:
            worst, pair = distance, [i, j]
    if worst is not None and worst > 1e-4:
        errors.append("near-best work predictions disagree")
    if best > archived_objective + tolerance:
        errors.append("best objective worse than the archived candidate")
    return {"best_objective": best, "near_best_attempts": near, "max_prediction_distance": worst,
            "most_distant_pair": pair, "reasons": errors}


def run_fits(inputs, report, save):
    work = Work(inputs)
    report["work_norm"] = work.norm
    report["bounds_k_b_ks_bs"] = [[0., *LOW], [work.scale_cap, *HIGH]]
    archived = (work.predict(inputs.original) - work.y) / work.norm
    baseline = float(archived @ archived)
    if not np.isfinite(baseline):
        raise ValueError("Invalid archived candidate objective")
    report["archived_objective"] = baseline
    predictions = []
    for row in report["attempts"]:
        row["status"] = "running"
        save()
        try:
            predictions.append(fit(work, row))
            row["status"] = "ok"
        except (Exception, KeyboardInterrupt) as exc:
            row.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            predictions.append(None)
            if isinstance(exc, KeyboardInterrupt):
                raise
        save()
    summary = consensus(report["attempts"], predictions, work.norm, report["archived_objective"])
    report["consensus"] = summary
    if summary["reasons"]:
        raise ValueError("Work-fit consensus unresolved")


def run(args):
    case = args.run
    dest = args.output / case if case else args.output
    dest.mkdir(mode=0o700, parents=not case, exist_ok=False)
    report = {"scope": "development_only", "status": "running", "case": case, "attempts": schedule()}
    if case is None:
        report["cases"] = {name: {"status": "not_run"} for name in RECEIPTS}
    path = dest / ("report.json" if case else "plan.json")

    def save():
        prior.write_json(path, report)

    save()
    try:
        env = context()
        report["context"] = env
        if case is None:
            for name in RECEIPTS:
                entry = report["cases"][name]
                entry["status"] = "checking"
                save()
                try:
                    identity = preflight(name, args.bundles, env["versions"])[0]
                except (Exception, KeyboardInterrupt):
                    entry["status"] = "failed"
                    raise
                entry.update(status="checked", inputs=identity)
        else:
            plan_bytes = (args.output / "plan.json").read_bytes()
            report["plan_sha256"] = pin = sha256(plan_bytes).hexdigest()
            plan = json.loads(plan_bytes)
            if (plan["status"] != "complete" or plan["context"] != env or list(plan["cases"]) != list(RECEIPTS)
                    or plan["attempts"] != schedule() or any(v["status"] != "checked" for v in plan["cases"].values())):
                raise ValueError("Plan incomplete or launch context changed")
            for earlier in RECEIPTS:
                if earlier == case:
                    break
                receipt = json.loads((args.output / earlier / "report.json").read_bytes())
                if ((receipt["case"], receipt["status"], receipt["plan_sha256"]) != (earlier, "complete", pin)
                        or receipt["consensus"]["reasons"] or receipt["inputs"] != plan["cases"][earlier]["inputs"]):
                    raise ValueError(f"Unresolved prerequisite {earlier}")
            identity, inputs = preflight(case, args.bundles, env["versions"])
            if identity != plan["cases"][case]["inputs"]:
                raise ValueError("Inputs differ from preflight")
            report["inputs"] = identity
            with np.errstate(invalid="raise", over="raise", divide="raise"):
                run_fits(inputs, report, save)
        report["status"] = "complete"
    except (Exception, KeyboardInterrupt) as exc:
        report.update(status="failed", error=f"{type(exc).__name__}: {exc}")
    save()
    print(f"{case or 'plan'} {report['status']}  {path}")
    return 0 if report["status"] == "complete" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--run", choices=RECEIPTS, metavar="CASE")
    parser.add_argument("--bundles", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    try:
        return run(parser.parse_args(argv))
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
