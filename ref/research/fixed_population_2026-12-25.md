# Can a separate evaluator keep all the input reflections?

**Yes, on these four development inputs.** A candidate evaluator fitted scales
using only work observations and included every eligible reflection in its
assigned work or free calculation. Two runs produced identical model factors
and private score records on M5. The [native audit](observed_reflections_2026-12-24.md)
shows where the standard command lost observations.

| Input | Work scored | Free scored | Additional work / free relative to the native fit |
| --- | ---: | ---: | ---: |
| [9TEU](data/fixed_population_2026-12-25/9TEU.json) | 75,787 | 3,828 | 5 / 0 |
| [6QX0](data/fixed_population_2026-12-25/6QX0.json) | 23,094 | 1,206 | 13 / 0 |
| [1SAR](data/fixed_population_2026-12-25/1SAR.json) | 6,505 | 723 | 11 / 0 |
| [6LE5](data/fixed_population_2026-12-25/6LE5.json) | 54,709 | 2,802 | 106 / 1 |

Each row links to the hashes of the exact work and free Miller indices
(H, K, L). Replaying the exclusions against these sets recovers the
native evaluator's returned sets. The candidate kept the 11 zero-amplitude
1SAR observations in work and (−3, 11, 5) in the 6LE5 free set.

The owner chose to develop a separate candidate while keeping the
[U06 policy](phenix_step1_user_selections_2026-11-15.md) unchanged.
These results support validation work for
[#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047),
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048) and
[#2112](https://github.com/CultureBotAI/protstruct_review/issues/2112).
The candidate has no registered channel, enrollment or scoring authority.
There was no refinement, real sleep partition or comparative trial.

## What the candidate computes

1. The [driver](../../scripts/adhoc/fixed_population_2026_12_25.py)
   rebuilds the eligible input in MTZ row order. It checks both file
   digests against the native audit. Eligibility and diagnostic free codes
   are the same as in that audit.
2. A [model-only worker](../../scripts/adhoc/fixed_factors_2026_12_25.py)
   receives the coordinates and ordered indices. It needs no amplitudes,
   uncertainties or flags. It computes complex atomic factors by cctbx
   FFT using `wk1995` and a single PHENIX solvent mask with probe 1.1 Å,
   shrink 0.9 Å and mask contributions at spacings of 3.0 Å or larger.
   The driver checks the unit cell, symmetry operations, atom count,
   finite values and index sequence. This is a separation of inputs.
   The worker runs under the same user account as the parent.
3. For each reflection let `s = 1/(4d²)`. Given complex atomic and mask
   factors `C` and `M`, the predicted amplitude is
   `k exp(−B s) |C + k_sol exp(−B_sol s) M|`.
   SciPy least squares minimizes the unweighted sum of squared amplitude
   residuals on work alone. It starts at the ratio of work amplitude
   norms for observed and atomic factors, with B = 0, k_sol = 0.3 and
   B_sol = 40 Å². The lower bounds in parameter order are 0, −100 Å²,
   0 and 0 Å². The solver uses Jacobian column scaling and at most
   200 function evaluations. The four fitted parameters apply unchanged
   to every partition. We chose this simple isotropic model and these
   numerical settings for a validation exercise. They leave the
   scientific estimator choice open.
4. For each group the diagnostic R value is the sum of absolute amplitude
   residuals divided by the sum of absolute observed amplitudes. A zero
   denominator stops the calculation. A scalar calculation checks the
   vector predictions and sums. It uses the same factors and fitted
   parameters. The private scores describe a different estimator from
   the registered PHENIX and Gemmi channels. They cannot establish
   refinement benefit or rank the models.

## What the checks establish

For each real input, replacing every free amplitude with twice its value
plus one changed the free residual while leaving the fitted parameters,
prediction hash and work result identical. The
[offline tests](../../scripts/test_fixed_population.py) also fit an
artificial case with known parameters. Changing its free and simulated
sleep amplitudes left predictions unchanged. Changing a work observation
changed the fit. Negative cases cover withheld work overlapping free,
altered crystal settings, missing or repeated indices and zero denominators.

**One fit warrants further scrutiny.** For 1SAR, B_sol was effectively
at its lower bound (about 1.3 × 10⁻¹⁴ Å²). Solver convergence alone says
little about identifiability. Assess sensitivity to starting values and
parameter constraints before interpreting the fitted values. The
synthetic recovery test verifies arithmetic under the assumed model.
Independent validation still needs comparable factors and solvent
treatment from another implementation. The Gemmi coverage check in the
native audit establishes index availability only. It cannot validate
these cctbx factors. Real sleep custody, a comparison across models on
a frozen population and any decision to register an estimator remain open.

## Replay on development data

Use the locked Python 3.12 benchmark environment and configured PHENIX
2.0-5936. Use the same pinned `tier` and `prior` caches as the
[native audit](observed_reflections_2026-12-24.md). Keep raw outputs
in private, fresh directories. Omit `--output` to check inputs only.

```bash
driver=scripts/adhoc/fixed_population_2026_12_25.py
out="$HOME/agent-work/protstruct_review/fixed-replay"
mkdir -p "$out"
uv run --locked --extra benchmark -- python "$driver" --case 1SAR --cache . --output "$out/1SAR"
```

Verify that `candidate.json` matches the 1SAR populations and passes the
free-amplitude and scalar checks. Verify the hashes of `private.json`
and the model-only inputs and factors before continuing. We repeated
this canary before the second pass. Exact numerical hashes describe the
recorded environment and can vary on another platform.

```bash
uv run --locked --extra benchmark -- python "$driver" --case 6LE5 --cache "$tier" --output "$out/6LE5"
uv run --locked --extra benchmark -- python "$driver" --case 6QX0 --cache "$tier" --output "$out/6QX0"
uv run --locked --extra benchmark -- python "$driver" --case 9TEU --cache "$prior" --output "$out/9TEU"
uv run --locked --extra benchmark -- python scripts/test_fixed_population.py
```
