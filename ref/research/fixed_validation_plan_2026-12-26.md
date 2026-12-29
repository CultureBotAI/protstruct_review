# Independent checks on the development evaluator

**Plan recorded 26 December 2026 before the new computations.**
This check uses only the four previously examined starting models in
[the candidate dossier](fixed_population_2026-12-25.md) at `09006d97d`.
It supports [#2112](https://github.com/CultureBotAI/protstruct_review/issues/2112),
[#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) and
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
The known 1SAR boundary fit motivates this diagnostic. The study keeps its
U06 rule. No prospective target, model change, cross-model ranking, R-free
selection, real sleep split, REFMAC calculation or freeze is part of it.

## Questions and predictions

1. Do independently calculated complex factors follow the same conventions?
   I expect a smaller relative discrepancy for atomic factors than solvent
   factors in each input. Atomic scattering tables and numerical algorithms
   differ. Mask gridding, radii and treatment of partial sites can also
   change phases or amplitudes. Record exceptions without tuning either
   route. Even agreement would establish consistency on a sample only.
2. Does starting far from the candidate's solvent parameters change the
   work-only fit more than constraining the solvent B parameter? I expect
   the 1SAR solution to approach the zero boundary again from both alternate
   starts and to show greater prediction change with a positive lower bound
   than with either start. Report all four inputs and every fit. No winning
   configuration will be selected.

## Frozen diagnostic procedure

Use the locked Python 3.12 environment on M5. Check the published hashes for
each model, MTZ, factor file and ordered index list. Recover both work and free
membership from the source and verify their exact hashes. Keep the full work
population, including zero amplitudes. The comparison reads no held-out
amplitudes for fitting or selection. The independent factor calculation
receives only the model, crystal and sample indices.

* Sort each work subset by reciprocal spacing squared and then integer HKL.
  Split at d = 3 Å, including equality on the longer-spacing side. Take
  32 evenly spaced ranks including endpoints in each nonempty subset,
  rounding down and using all rows if smaller. Calculate atomic factors by
  Gemmi 0.7.5 direct X-ray summation on the first and only model. Compare
  solvent factors only on the longer-spacing side. Calculate a Gemmi solvent
  mask with Cctbx radii, probe 1.1 Å and shrink 0.9 Å on a symmetry-compatible
  grid rounded up from 0.6 Å spacing, with island removal disabled. Use the
  volume-scaled complex Fourier transform. Repeat the mask at 0.4 Å to assess
  grid dependence. Preserve input coordinates, site occupancies and symmetry.
  Compare the primary atomic and mask discrepancies on the same long-spacing
  keys. Also report the short-spacing atomic check and the fine-grid mask.
* For each subset report its unique count and index digest, and
  `sqrt(sum(abs(Gemmi - saved)^2) / sum(abs(saved)^2))`. No phase rotation,
  conjugation choice or fitted scale. Report empty or zero-norm comparisons
  as unavailable. Verify the mask cutoff behavior in the stored factors
  separately. A discrepancy alone cannot determine which method is right.
* Use the [saved fit definition](fixed_population_2026-12-25.md) on all
  work rows, with the original norm-ratio initial scale and B = 0. Reproduce
  the original start (0.3, 40) for (solvent scale, solvent B in Å²), then
  (0.1, 5) and (0.6, 100). Separately repeat the original start with the
  solvent B lower bound raised from 0 to 10 Å². Keep the original solver,
  other bounds, evaluation limit and objective. Report the parameters,
  change in work prediction norm relative to the reproduced fit using the
  same difference formula, and work sum of squares relative to that fit.
  Report approach to the zero boundary as B below 0.001 Å². This is a
  numerical description only. Require finite parameters and predictions,
  positive scale, converged fits and baseline reproduction within 1e-6
  absolute plus 1e-6 relative per parameter. Preserve a failed check.

## Execution and limits

Check all inputs offline before fitting. Run 1SAR first and inspect the
persisted output, all variants and measured time before 6QX0, 9TEU and
6LE5 on the same path, serially. Record missing and failed comparisons
explicitly. Stop on identity or execution failure and retain any partial
evidence. Use a new output directory per attempt. Keep raw values and
machine paths private. Publish only the development diagnostics, provenance
and their limits. Four deliberately chosen controls cannot establish
population-level effects, calibration, study power or general equivalence.
The comparison can falsify consistency on these keys and reveal sensitivity
to these choices. Other starts, generalization and parameter identifiability
remain open even if all four cases agree.
