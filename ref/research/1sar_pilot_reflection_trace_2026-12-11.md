# Which observations changed in the 1SAR reporting pilot?

In the December 9 pilot, 11 eligible work-set reflections had zero observed amplitude,
positive uncertainty and a valid work flag in the input. At those same Miller indices
(HKLs), the exported MTZ contains a missing amplitude and uncertainty. It retains the
work flag. These are exactly the 11 eligible zero-amplitude reflections in the input.
The pilot's registered reflection-retention result remains `not_preserved`.
[Original pilot and retained files](phenix_installed_reporting_pilot_2026_12_09_results.md).

| Population | Input MTZ | Exported MTZ |
|---|---:|---:|
| Distinct HKLs in the file | 7,248 | 7,262 |
| Eligible observed reflections | 7,228 | 7,217 |
| Eligible work reflections | 6,505 | 6,494 |
| Eligible free reflections | 723 | 723 |

The eligibility check reads `F-obs`, `SIGF-obs` and `R-free-flags`. It accepts a finite
amplitude, finite positive uncertainty and flag 0 (work) or 1 (free). For example, at
(0, 20, 10) those input values are 0, 28.16650390625 and 0. The output contains NaN, NaN
and 0. All 7,217 observations eligible on both sides have identical amplitudes,
uncertainties and flags. The original 20 ineligible input indices remain present.

The export also adds **14 distinct indices**. On all 14, the three observation/flag
columns are NaN. The map-coefficient columns `2FOFCWT` and `PH2FOFCWT` contain
finite values at every one of them. These are the only populated data columns on the
added indices. The same map-coefficient pair is populated at all 11 invalidated
indices. The retained settings enable filling missing observations for this map and
disable it for the separately labelled no-fill map. The pilot's `added_all_nan_rows`
field describes only the selected observation and flag columns. [Effective settings](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/jobs/refine/work/reporting_pilot_001.eff).

**Where the change occurred.** The first “before refinement” statistics already use
7,217 reflections. The first macrocycle and the logged outlier-removal steps report the
same count. The MTZ comparison identifies the affected indices and the condition that
makes them ineligible on readback. The native log records counts at these stages,
without a row-level decision trace for the earlier input processing.
[Native log](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/jobs/refine/work/reporting_pilot_001.log).

The M5 installation of PHENIX 2.0-5936 supplies a specific explanation. In
`iotbx/extract_xtal_data.py`, `_extract_data()` returns a regularized array (line 516).
The extractor uses that array as the source of the exported observations (lines 312
and 348–360). In `cctbx/miller/__init__.py`, `regularize()` removes zero-sigma or
zero-data observations only if the sigma array survives `sigmas_are_sensible()`
(lines 2391–2403). All 11 affected observations have zero data. The extractor file
matches its SHA-256 in the [pilot qualification](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/qualification.json)
(`ae19ae6c380fcf4a080897a6820aac9e2b8a49eeabac973c5126b7d793980d5c`).
The Miller module was inspected on M5 on December 11
(`c57feb3a1cee7bda6ed1680d18539163da2b682682381ce56dc3d2c6eac9439f`).
The pilot recorded the build and selected source files. Attribution to this
internal function rests on the installed source, row values and logged counts.

A future paired experimental-fit comparison needs a common observed population, the
same free flags and the same estimator at both endpoints. Report any exclusions
against the original input population before interpreting a change in R-free.

## Reproduce the row comparison

Run from the repository root. The helper verifies the original manifest and both MTZ
digests, reads the MTZ columns with Gemmi and joins unmodified Miller indices. It
checks the observed population change against the pilot audit and emits every data
column for each affected index. JSON `null` represents an MTZ NaN.

```bash
uv run --locked --extra benchmark -- python scripts/adhoc/trace_1sar_pilot_reflections.py |
  diff - ref/research/data/phenix_reporting_pilot_2026_12_09/reflection-row-trace.json
```

[Per-index data](data/phenix_reporting_pilot_2026_12_09/reflection-row-trace.json) ·
[Derivation](../../scripts/adhoc/trace_1sar_pilot_reflections.py) ·
[Original audit](../../scripts/t03_reflection_retention.py)
