# Does the fixed-population solver reproduce its best work predictions?

Result-free development protocol for #2154, #2112, #1047 and #1048.
The [previous check](fixed_validation_2026-12-27.md) found two converged
1SAR predictions 10.68% apart. The high start had a 6.12% higher work sum
of squares. We expect some starts to remain above the best objective on
1SAR. The question is whether both algorithms repeatedly find the same
best work predictions within the declared search box on each input.

## Inputs and estimator

Use the archived second-pass bundles for 1SAR, 6QX0, 9TEU and 6LE5 in
that order. The [driver](../../scripts/adhoc/solver_stability_2026_12_28.py)
reuses the [26 December preflight](../../scripts/adhoc/fixed_validation_2026_12_26.py).
It checks candidate and source receipts, model and MTZ bytes, ordered HKLs,
complex atomic and mask factors, crystal and both partition identities.
Match artifacts and work order against the byte-pinned independent-check
receipts. Keep the archived mask untouched. Every eligible work amplitude,
including zero, enters in MTZ order. Free membership serves only the input
audit. The solver receives work rows alone.

Use the [candidate prediction](fixed_population_2026-12-25.md) with observed
work amplitudes F, atomic factors C and mask factors M. With `s = 1/(4d²)`,
let `u = exp(−B × s) |C + ks exp(−B_sol × s) M|`.
The prediction is `p = k u`.
Minimize the unweighted work sum of squares, expressed for comparison as
`J = ||p − F||² / ||F||²`. Define `k0 = ||F|| / ||C||`. Use one finite
box throughout. In parameter order `(k, B, ks, B_sol)` its endpoints are
`(0, −100, 0, 0)` and `(100 k0, 200, 2, 300)`. Both B values are in Å².
The upper limits bound this diagnostic. A fit on a face is interpretable
only within this box. The separate prior B_sol ≥ 10 perturbation used the
original seed and changed the objective's domain. All starts here use
the common box.

## Twenty attempts per case

Start each shape at B = 0. Use solvent pairs `(0.3,40)`, `(0.1,5)`,
`(0.6,100)`, `(0.1,100)`, `(0.6,5)` in order. These include every previous
seed plus the two crossed extremes. Run all five starts for each algorithm,
then repeat the entire schedule from scratch in the same process.

| Algorithm | Initial scale and objective | Frozen settings |
|---|---|---|
| Joint trust-region reflective least squares | Start at k0. Fit all four parameters to the vector `(p − F) / norm(F)`. | SciPy TRF, two-point Jacobian, Jacobian column scaling, ftol = xtol = gtol = 1e−12, max_nfev = 400. |
| Profiled L-BFGS-B | At every shape, including the start, solve `k = clip((F·u)/(u·u), 0, 100 k0)`. Minimize scalar J over the three remaining coordinates, linearly mapped to [0,1]. | Three-point differences, ftol = 1e−14, gtol = 1e−8, maxiter = 400, maxfun = 4096, maxls = 40. SciPy may finish a numerical gradient beyond maxfun. |

The methods share the inputs, forward prediction and SciPy installation.
Their independent numerical steps check the optimization. Factor accuracy,
global optimality, parameter identification and transfer to new structures
remain outside the inference.

## Decision rule fixed before replay

1. Require all 20 scheduled endpoints to converge with finite in-box
   parameters, positive fitted scale and finite work predictions and objectives.
   A zero work or atomic norm, undefined profile, changed input or incomplete
   schedule leaves the check unresolved. Retain every endpoint available,
   including higher local minima and unsuccessful solver returns.
2. Compare each repeat to its matching first attempt. Require
   `|ΔJ| ≤ 1e−12 + 1e−10 min(J1,J2)` and
   `||p1 − p2|| / ||F|| ≤ 1e−10` for all ten pairs.
3. Let `Jmin` be the lowest objective across all 20 attempts and
   `t = 1e−10 + 1e−7 Jmin`. Require `Jmin ≤ Jarchived + t`, with
   `Jarchived` evaluated once on work at the original archived parameters.
   Every attempt with `J ≤ Jmin + t` belongs to the near-best set.
   Each solver in each repeat must contribute at least two distinct starts.
4. Across **every pair** in that set require
   `||pi − pj|| / ||F|| ≤ 1e−4`. Retain the maximum and its pair of
   zero-based attempt indices. Different parameters can give identical
   predictions, for example when the solvent contribution vanishes.
   Parameter equality plays no part in this decision.

These numerical tolerances apply only to this development check. U06 governs
the study's exact membership requirement. Production thresholds, evaluator
admission, enrollment and the real sleep partition require separate decisions.

## Offline replay after the protocol commit

Use the same Bash function for every invocation from this M5 worktree.
The fresh private output root is created by the plan. It holds input
identities and the context hashes. Planning does no fitting or prediction.

```bash
cd "$HOME/agent-work/protstruct_review/study-20261226/factors"
stability() {
    env -i PATH=/usr/bin:/bin LC_ALL=C PYTHONHASHSEED=0 \
        OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 \
        .venv/bin/python scripts/adhoc/solver_stability_2026_12_28.py \
        --bundles ../../observations-20261224-evidence \
        --output ../factors-evidence/stability28 "$@"
}
stability --plan && stability --run 1SAR
```

Inspect `stability28/plan.json` and `stability28/1SAR/report.json`.
After a complete canary run, use the same function in the same shell.

```bash
stability --run 6QX0 && stability --run 9TEU && stability --run 6LE5
```

Each case rechecks the environment, plan, preceding case statuses and its
input identities. The private case report checkpoints each attempt, including
solver termination, evaluations, parameters, raw SSE, J and a SHA-256 of
the complete work prediction as little-endian float64 in MTZ work order.
The parameters and pinned factors reconstruct that vector. An attempt
exception is retained and remaining starts still run. An interruption
leaves later slots explicitly unrun. Any failure stops progression to the
next case. Preserve the directory on failure and use a fresh root for a
declared replay. No case-specific retuning or further starts enter this check.
