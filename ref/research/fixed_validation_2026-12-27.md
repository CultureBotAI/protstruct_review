# The 1SAR work fit depends on its starting values

On 27 December 2026 we checked the separate [fixed-population candidate](fixed_population_2026-12-25.md)
on four development inputs. The original fit reproduced in every case.
**For 1SAR, raising the starting solvent scale and B together changed the
predicted work amplitudes by 10.68% in relative norm.** The corresponding
change was below 0.001% on each other input. This sensitivity belongs to
the candidate's work-only fit. It does not explain why native PHENIX
[excluded observations](observed_reflections_2026-12-24.md).

These checks address [#2112](https://github.com/CultureBotAI/protstruct_review/issues/2112),
[#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) and
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
The [plan](fixed_validation_plan_2026-12-26.md) was committed at
[`c8fd975`](https://github.com/CultureBotAI/protstruct_review/commit/c8fd975dab37dc6ab495e943912fd141a7f9b4fc)
before the computations. Both predictions met counterexamples.

## Comparing independent calculations

Each number is the norm of the complex difference divided by the norm of
the saved factors, with no fitted scale or phase adjustment. We used
32 work reflections per nonempty spacing group. The two mask calculations
used exactly the same long-spacing keys as the first atomic comparison.
The column headings give requested grid spacing. Each receipt records
the grid dimensions and achieved spacings.

| Input | Atomic, d ≥ 3 Å | Atomic, d < 3 Å | Mask, 0.6 Å grid | Mask, 0.4 Å grid |
|---|---:|---:|---:|---:|
| [9TEU](data/fixed_validation_2026-12-27/9TEU.json) | 0.01579 | 0.005641 | 1.100 × 10⁻⁷ | 0.03109 |
| [6QX0](data/fixed_validation_2026-12-27/6QX0.json) | 0.008798 | 0.003681 | 7.810 × 10⁻⁸ | 0.04130 |
| [1SAR](data/fixed_validation_2026-12-27/1SAR.json) | 0.008566 | 0.01406 | 3.966 × 10⁻⁸ | 0.05272 |
| [6LE5](data/fixed_validation_2026-12-27/6LE5.json) | 0.01103 | No such rows | 4.964 × 10⁻⁷ | 0.2674 |

We expected smaller discrepancies for atomic factors than for mask
factors. All four showed the reverse on the primary 0.6 Å grid.
With the finer grid the discrepancy for masks exceeded the atomic
discrepancy in each case. In 6LE5 it reached 26.74%. Grid choice therefore
matters when reproducing these mask factors. This check leaves open which
grid best describes the solvent. The saved mask was zero for every
short-spacing row where that group existed, across work and free combined.

Gemmi used direct X-ray summation for the atomic comparison. The saved
factors used cctbx FFT with `wk1995`. For the mask, Gemmi used Cctbx
radii, a 1.1 Å probe and a 0.9 Å shrink distance. The mask implementation
ignored zero-occupancy sites and gave the other included atoms full weight.
Input occupancies were preserved. A different algorithm, scattering table
or mask sampling can contribute to a discrepancy. This sample cannot
establish full factor equivalence or the accuracy of either implementation.

## Work-only fit sensitivity

We kept the candidate's saved complex factors for these fits. Every row
uses the whole eligible work set in MTZ order, including the 11 zero
amplitudes in 1SAR. Free observations contributed to the membership check
only. Each change below is a relative norm against the original prediction.
The low and high starts changed both solvent parameters, from (0.3, 40)
to (0.1, 5) or (0.6, 100). The last column used the original start and
raised the solvent B lower bound from zero to 10 Å².

| Input | Work rows | Original solvent B (Å²) | Low start | High start | Raised bound |
|---|---:|---:|---:|---:|---:|
| 9TEU | 75,787 | 23.005 | 2.19 × 10⁻⁷ | 3.65 × 10⁻⁷ | 2.16 × 10⁻⁷ |
| 6QX0 | 23,094 | 9.884 | 8.21 × 10⁻⁷ | 9.44 × 10⁻⁷ | 1.11 × 10⁻⁴ |
| 1SAR | 6,505 | 1.26 × 10⁻¹⁴ | 9.49 × 10⁻⁸ | 0.1068 | 0.01689 |
| 6LE5 | 54,709 | 67.084 | 3.23 × 10⁻⁶ | 7.44 × 10⁻⁶ | 2.41 × 10⁻⁸ |

For 1SAR the original and low starts reached the defined near-zero region.
The high start converged at B = 16.38 Å² and left the work sum of squares
6.12% higher than the original. The raised bound gave B = 10.00 Å² and a
0.75% increase. We expected the bound to matter more than either start.
The high start contradicted both the boundary and sensitivity predictions.
A convergence flag alone cannot establish that this estimator gives a
stable comparison. The four inputs cannot support a population-level
conclusion or a selection among configurations.

## Replay and study status

Use the [offline driver](../../scripts/adhoc/fixed_validation_2026_12_26.py)
with the locked Python 3.12 benchmark environment. It requires the exact
second-pass candidate bundles with the public receipt in `candidate.json`,
the MTZ, coordinates, indices and model factors. Each receipt above binds
the inputs, software, plan, partition identities and solver. The private
diagnostic files stay outside Git. Run preflight on all four inputs first.
For one fresh replay from a parent containing the original bundles, run

```bash
py=.venv/bin/python
driver=scripts/adhoc/fixed_validation_2026_12_26.py
for id in 1SAR 6QX0 9TEU 6LE5
do
    "$py" "$driver" --case "$id" --bundle "$bundles/$id-c2" || exit 1
done
"$py" "$driver" --case 1SAR --bundle "$bundles/1SAR-c2" --output "$out/1SAR"
```

Set `bundles` to the local bundle parent and `out` to a fresh private
parent directory. Check both output files, all four fit statuses and the
sample and partition hashes before repeating the last command with 6QX0,
9TEU and 6LE5, in that order. On M5 the 1SAR canary completed in 0.632 s.
A second invocation into another directory reproduced both the report and
private diagnostics byte for byte. [Synthetic tests](../../scripts/test_fixed_validation.py)
exercise symmetry, scaling, missing subsets and withholding.
[Receipt tests](../../scripts/test_fixed_validation_records.py) check
the four published summaries against their inputs and the stated comparisons.

Record the two counterexamples in [#2114](https://github.com/CultureBotAI/protstruct_review/issues/2114)
for replay. Before selecting an estimator, specify how to handle divergent
converged fits and bind mask sampling to the implementation. U06 still
requires exact membership. No change was made to the registered channels.
The real sleep split, custody, model comparisons and study freeze remain open.
