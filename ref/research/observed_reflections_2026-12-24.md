# Which reflections did PHENIX use for the four development models?

The first fit in `phenix.model_vs_data` used fewer observations than the
eligible input for all four starting models. **6LE5 lost one free reflection**
as well as 106 work reflections. The smallest spacing and resolution tier
were unchanged in every case. An unchanged resolution limit therefore
cannot establish that two evaluators scored the same data.

This input check follows the [profile dry runs](native_profiles_2026-12-23.md)
for [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047)
and [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
The table uses one development input per tier. The four 6LE5 profiles share
the same coordinates and diffraction data, so 6LE5 contributes one example.
The evaluator reads the starting files directly. No refinement cycle ran.

| Model | Tier | Smallest eligible spacing (Å) | Input work / free | After extraction | First and returned fit | Lost work / free |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [9TEU](data/observed_reflections_2026-12-24/9TEU.json) | 1 | 0.900013 | 75,787 / 3,828 | 75,787 / 3,828 | 75,782 / 3,828 | 5 / 0 |
| [6QX0](data/observed_reflections_2026-12-24/6QX0.json) | 2 | 1.349878 | 23,094 / 1,206 | 23,094 / 1,206 | 23,081 / 1,206 | 13 / 0 |
| [1SAR](data/observed_reflections_2026-12-24/1SAR.json) | 3 | 2.500022 | 6,505 / 723 | 6,494 / 723 | 6,494 / 723 | 11 / 0 |
| [6LE5](data/observed_reflections_2026-12-24/6LE5.json) | 4 | 3.100066 | 54,709 / 2,802 | 54,709 / 2,802 | 54,603 / 2,801 | 106 / 1 |

## Where the observations left the calculation

**1SAR.** Extraction dropped all 11 eligible zero-amplitude work observations.
Their exact Miller indices (H, K, L) match the [earlier reporting pilot's
row trace](1sar_pilot_reflection_trace_2026-12-11.md). The current run uses
the [six-column projection](1sar_input_qualification_2026-12-08.md).
The pilot used a different file. The present observation applies to the
current PHENIX evaluator. It cannot reconstruct historical REFMAC membership.

**9TEU, 6QX0 and 6LE5.** Extraction preserved all eligible indices.
The first fit had already removed 5, 13 and 107 observations respectively.
Those counts agree with the native log's outlier counts. No second
header-cutoff block ran on any of the four inputs. The reports list the
lost indices by stage and partition. They leave the specific reason for
each outlier rejection unassigned.

For 6LE5 the deposited diffraction file marks **(−3, 11, 5)** as free
(status `f`, numeric code 0), with amplitude 66.19 and uncertainty 25.90.
The [measured-only projection](tier_controls_2026-12-23.md) encodes
that status as 1. PHENIX read the observation as free and then omitted
it from the first fit. This changes the denominator for a proposed
R-free comparison. Its effect on a paired change in R-free is unknown.
For 9TEU the diagnostic convention uses code 0 in `R-free-flags`.
The other three input MTZ files use code 1. No flags were generated.

## How we checked the populations

The [driver](../../scripts/adhoc/observed_reflections_2026_12_24.py)
checks the model and MTZ digests against the December 23 records and reads
the eligible rows with the [Stage 3 reader](../../scripts/phenix_stage3_evaluators.py).
The reader checks the MTZ data with Gemmi and the underlying MTZ words.
Eligibility retains finite amplitudes including zero, positive finite
uncertainties and the specified valid flags. Work here precedes any sleep
partition. This run used no held-out cases.

The [native reader](../../scripts/adhoc/read_model_vs_data_2026_12_24.py)
calls the same `mmtbx.model_vs_data.run` entry point as the installed
PHENIX 2.0-5936 command, with the specified labels and `wk1995`. A Python
return trace reads the extracted arrays, the first model retained as
`fmodel_cut` and the returned model. Each flag array must align with the
corresponding observed indices. We compare unmodified H, K, L triples,
require unchanged work/free assignments, reject duplicates and additions,
and record each removal. We compare every surviving amplitude and
uncertainty exactly at extraction.

The first 1SAR canary stopped when a strict equality check encountered
the native scale change. In the pinned build, `apply_scale_k1_to_f_obs`
in `mmtbx/f_model/f_model.py` can rescale both arrays. For each later
stage, the ratio of the first surviving uncertainty to its earlier value
gives a candidate multiplier. Every surviving uncertainty and amplitude
must agree with that same positive multiplier to a relative tolerance
of 1e−12, with zero absolute tolerance. The first-fit factors were about
10.79059 for 9TEU, 1 for 6QX0, 1.37782 for 1SAR and 1.79947 for 6LE5.
This tests numerical proportionality. It cannot establish which indices
the native optimizer used to estimate a scale.

**Independent coverage check.** Gemmi 0.7.5 `sfcalc` received a separate
MTZ containing only work indices, amplitudes and uncertainties. The driver
checks the written rows in input order, the cell and the space group. It
requests cctbx radii, a 1.1 Å probe, 0.9 Å shrink and a zero signal-to-noise
cutoff. To cover the resolution boundary it computes factors to 0.001 Å
beyond the rounded input spacing. The output contains a finite calculated
amplitude for every eligible input index on all four models. Additional
calculated indices have no role in the observation counts. The CLI
reported as many scale points as there were positive work amplitudes,
including 6,494 of 6,505 work rows in 1SAR. The log gives a count only.

Gemmi coverage cannot establish equivalence of scattering tables, masks,
scaling methods or scores. The CLI invocation does not establish the
selected `wk1995` convention in Gemmi. These runs provide no raw or
20-bin comparative score. Native log scores stay outside the study.

## Consequence for the proposed comparison

The [U06 policy](phenix_step1_user_selections_2026-11-15.md) requires
the same indices in each work, free and sleep partition. All four
examples already fail the necessary input-membership check before a
sleep split. Preserve the original domain. Taking an intersection after
fitting would let each model affect its own evaluation population.
For [#2112](https://github.com/CultureBotAI/protstruct_review/issues/2112),
the [separate candidate](fixed_population_2026-12-25.md) tests whether a
work-only fit can keep all eligible observations. Any change to the
selected estimator requires
an explicit scientific decision before use. These diagnostics leave
the prospective study, profile selection and comparative figures pending.

## Reproduce the check

Use the repository's locked Python 3.12 benchmark environment with the
configured PHENIX and Gemmi installations. Point `prior` at the pinned
9TEU cache and `tier` at the pinned 6QX0 and 6LE5 mmCIF pairs described
in the [profile record](native_profiles_2026-12-23.md). The 1SAR files
are in the repository. Each output directory must be new.

```bash
driver=scripts/adhoc/observed_reflections_2026_12_24.py
out="$HOME/agent-work/protstruct_review/observed-replay"
mkdir -p "$out"
uv run --locked --extra benchmark -- python "$driver" --case 1SAR --cache .
uv run --locked --extra benchmark -- python "$driver" --case 1SAR --cache . --output "$out/1SAR"
```

Omitting `--output` checks the sources without running the evaluators.
Check the 1SAR record against the table, including the 11 excluded indices,
the nonempty native arrays and the saved work and calculated MTZ files.
The default command records discrepancies. Adding `--require-input-domain`
in a fresh directory returns status 2 after saving the evidence when
coverage fails. We verified that behavior on 1SAR. The check applies to
this driver and does not modify the production study contracts.

```bash
uv run --locked --extra benchmark -- python "$driver" --case 6QX0 --cache "$tier" --output "$out/6QX0"
uv run --locked --extra benchmark -- python "$driver" --case 9TEU --cache "$prior" --output "$out/9TEU"
uv run --locked --extra benchmark -- python "$driver" --case 6LE5 --cache "$tier" --output "$out/6LE5"
uv run --locked --extra benchmark -- python scripts/test_observed_reflections.py
```

Two completed passes on M5 produced byte-identical native arrays and
reports for each case. The artifact hashes identify those runs. Native
logs and local version records may vary across installations. Partition
hashes cover sorted H, K, L lists. Observation hashes cover sorted
`[H,K,L,F,SIGF,is_free]` rows. The work projection hash covers
`[H,K,L,F,SIGF]` in source order. All three use compact ASCII JSON.
The [offline tests](../../scripts/test_observed_reflections.py) replay
1SAR from the pinned input and exercise altered flags, indices, scales,
cutoff blocks, work-only projections and calculated coverage.
