# Retained case/evaluator qualification — 2026-12-12

This matrix joins retained readouts to their actual subjects, populations and
methods. It supports DQ05 under [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048)
and exposes DQ01 input gaps under [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047).
It does not complete either study requirement or promote scientific readiness.

**Eight groups cover 1SAR, 7R2H, 6Q01 and 2VXN.** The first actual 1SAR row
passed source verification before expansion. Its exact
[Phase A source archive](../../scripts/adhoc/source_history/case_evaluator_phase_a_2026_12_12/)
preserves the initial verifier, matrix and receipt. The
[machine-readable matrix](data/retained_case_evaluator_qualification_2026-12-12.json)
contains the exact paths, hashes, sizes, source pointers and retained values.
It distinguishes subject measurements from cohort aggregation and is separate
from the manuscript figure table in
[PR 1982](https://github.com/CultureBotAI/protstruct_review/pull/1982).

## First row: 1SAR input-domain reflection retention

| Field | Qualified retained evidence |
|---|---|
| Subject and stages | Archived **START** used as input to the **December 9 one-cycle reporting pilot**. This endpoint is not historical packaged R4, later R5/R6 or an absent R7 model. |
| Actual baseline | [Model](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/original.pdb), SHA-256 `6b34c5d0…f869e4`; [MTZ](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/original.mtz), `f36d5fe6…850ab2`. Full hashes and sizes are in the matrix. |
| Actual endpoint | [Model](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/jobs/refine/work/reporting_pilot_001.pdb), `6f03ca29…a550f`; [MTZ](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/jobs/refine/work/reporting_pilot_001.mtz), `cefd14d9…7c4dc2`. |
| Source record | [Capture manifest](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/manifest.json), `/report/reflection_retention/audit`, agrees with `capture_report` in the [installed report](data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json). Agreement is between two retained forms of the same audit. |
| Method and units | [`audit_mtz_retention`](../../scripts/t03_reflection_retention.py): input-defined HKL domain, finite F including zero/negative values, finite positive SIGF and explicitly encoded integer flags. Counts are reflections; Miller indices are integer triples. Status is categorical. No positive-F-only or surviving-intersection replacement is used. |
| Columns and free definition | Dataset 1: `F-obs` (F), `SIGF-obs` (Q), `R-free-flags` (I) in both MTZs. Encoded flag values are 0/1; free value is 1. |
| Input population | 7,248 raw rows; **7,228 eligible = 6,505 work + 723 free**. Twenty rows have nonfinite F. Eleven eligible rows have F equal to zero. |
| Output population | 7,262 raw rows; **7,217 eligible = 6,494 work + 723 free**. Forty-five rows have nonfinite F. Fourteen added rows have an empty selected `F-obs`/`SIGF-obs`/`R-free-flags` triplet; this does not mean every exported MTZ column is empty. The exact 11 invalidated input HKLs remain in the retained audit and machine-readable row. |
| Denominator and membership | The input-defined eligible domain is the retention reference. The output eligible count is reported separately. Counts do not establish complete membership: the retained MTZ bytes and existing audit supply that evidence. This source verifier does not reconstruct atom/HKL membership or repeat the MTZ calculation. |
| Producer | Native PHENIX build **2.0-5936**; native and worker return codes are 0. The retained report says `operational_capture_complete` and `scientific_status=informational_only`. Original outer collector failure and corrected offline interpretation remain separately documented below. |
| Independent evidence or gap | The installed report uses the same capture audit and implementation; equality is not an independent oracle. No independent refinement-benefit or matched-estimator R-free comparison is established by this row. |
| Supported comparison | Subject-level accounting of the changed retained reflection domains. The retained finding remains **`not_preserved`**. An unchanged free count and unchanged surviving observations do not make the full input-defined domain preserved. No fixed-domain paired-fit or refinement-benefit claim follows. |

This row is not a cohort aggregate or a new scientific measurement. It carries
the source's false readiness/execution flags, null selected provider, empty
outcomes and criterion bindings, and held REFMAC follow-up. It neither selects
a new scientific policy nor changes the historical inputs or native attempt.

The [pilot results record](phenix_installed_reporting_pilot_2026_12_09_results.md)
and [execution-source history](../../scripts/adhoc/source_history/phenix_reporting_attempt01_2026_12_09/README.md)
preserve native/worker success separately from original outer collector exit 2
and the later corrected offline report. The row analysis in
[PR 1980](https://github.com/CultureBotAI/protstruct_review/pull/1980) explains
the invalidated rows; explanation does not change the retained status.

## Verify the declared matrix

From a checkout, use the repository-selected Python:

```bash
uv run --locked --extra benchmark -- python scripts/adhoc/check_retained_case_evaluators_2026_12_12.py
```

The verifier preserves those first-row checks and verifies the seven additional
groups below against pinned source records, actual retained archive members and
prepared models. Method, denominator and comparison metadata are checked as
well as values. Generated rows are detached from the verifier's expectations,
so changing a returned row cannot change what a later check accepts.
`--emit-matrix` prints the matrix derived from these fixed
sources; it does not write inputs or calculate new scientific measurements.
Default verification checks the committed companion and prints a JSON receipt;
a contradiction returns exit 2. It performs no native execution, full capture
or MTZ replay, new measurement or quality grading. Source verification can
succeed while `all_case_artifacts_available=false` and
`prospective_qualification_complete=false` remain explicit. Narrative and the
scientific scope still require separate read-only review.

## Historical 1SAR coordinate and fit groups

The actual archive and START/R4/R5/R6 model members are hashed. The
[retained assessment](data/refinement_assessment_1sar_and_controls_2026-10-18.json)
reports START-to-R4 raw Cα RMSD **0.4229 Å** and global Kabsch-superposed RMSD
**0.4191 Å**, each on **192 shared Cα atoms**, 96 per chain. These are different
estimators. Written water-atom inventory **0 → 146** is a separate count and
does not use 192 as a denominator. Current `assess_refinement.py` source
documents the selection/estimator semantics; its current hash is not a claim
about exact historical executable bytes. The complete historical selected-key
list is not retained in this summary or reconstructed by the verifier.

The historical PHENIX R-work/R-free sequence is START **0.3334/0.3956**, R4
**0.1564/0.2116**, R5 **0.1555/0.2104** and R6 **0.1539/0.2068**. R4 PDB-header
**0.1563/0.2114** is a distinct source, not a substitute for the evaluator row.
The retained [September 7 EVAL rows](../../data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-07.yaml)
and [September 23 historical rows](../../data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-23.yaml)
identify `phenix.model_vs_data` as the evaluator. The matrix binds each of the
eight values to its fixed source bytes, measurement ID, tool and model subject.
These remain historical reported oracle values, not a new evaluator execution.

For R4, the [documented command](../../data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-07.md)
names `data/1sar_final.pdb` and `data/1sar.mtz`. The exact archive MTZ member is
retained: 469,312 bytes, SHA-256 `f36d5fe6…850ab2`; the complete identity is in
the matrix. This establishes the documented model/data pairing, not effective
runtime argv or reflection-selection evidence. This join does not assign an
exact dataset to START, R5 or R6 from that R4 command.

Each selected stage has its own actual model member. R7 is log-reported with no
retained coordinate endpoint. Effective historical evaluator HKL memberships, work/free
denominators and cross-stage scaling equivalence are unavailable here. These
reported values do not establish an independently measured refinement-benefit
trajectory. 1SAR remains distinct from the unresolved 1NAR request.

## Native START T05 group

The [populations](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/populations.json)
and [comparison](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json)
retain full native membership, contacts and invocation bindings. The matrix
hashes the actual original/prepared models and references complete collections
by source pointer, canonical collection digest and count rather than duplicating
thousands of keys. Membership is never inferred from count alone.

| Route | Prepared source/target atoms | Serious label pairs | Score denominator | Retained score |
|---|---:|---:|---:|---:|
| Standalone legacy | 2,882 / 2,882 | 93 | 2,884 atoms | 32.246879334257976 |
| PHENIX raw nonfast | 2,884 / 2,884 | 94 | 2,884 atoms | 32.59361997226075 |

Score units are serious label pairs per 1,000 denominator atoms. Standalone
uses unordered `bo`/`wo` pairs at field-5 minimum gap ≤ −0.4, without H-bond
subtraction, and an occupancy-unfiltered non-HOH prepared-atom denominator.
PHENIX groups adjacent identical directed labels, uses the first type and
field-6 minimum gap, then unordered `bo` pairs at gap ≤ −0.4 minus `hb` pairs;
its denominator is the native count-selected source population. The 1,386
prepared H/D keys per route form a separate inventory. Equal denominator and
H/D key sets do not mean equal H coordinates: retained hydrogen coordinates
differ. Shared Probe lineage, different preparation and contact definitions
leave independence, causal decomposition and scientific comparison admission
unestablished. The checker neither replays native tools nor attests installed
internals; not every external tool/dictionary byte is distributed. This group
is START validation preparation, not a refinement trajectory or the R4 written
hydrogen census already covered by the manuscript table.

## Round 4 groups: 7R2H and 6Q01

The [Round 4 rows](data/negative_control_round4_recover.json) retain state-minus-
deposition R-free deltas, not absolute R-free or direct perturbed-to-recovered
fit deltas. Each channel has its own effective free-reflection population;
complete HKL membership and denominators are unavailable in these summaries.

| Case/state | PHENIX / bin-rescaled Gemmi / REFMAC ΔR-free | Raw all-shared Cα RMSD (Å) | Raw unmasked Cα RMSD (Å), subset n |
|---|---|---:|---|
| 7R2H perturbed | 0.2872 / 0.2863 / 0.2766 | 0.2769 | 0.2837, n = 114 |
| 7R2H recovered | 0.0110 / 0.0110 / 0.0119 | 0.0156 | 0.0154, n = 114 |
| 6Q01 perturbed | 0.2762 / 0.2761 / 0.2341 | 0.2417 | 0.2303, n = 98 |
| 6Q01 recovered | 0.0341 / 0.0351 / 0.0239 | 0.0462 | 0.0174, n = 98 |

Both Cα estimators are **unsuperposed** and compare each state to deposition.
The all-shared count was not retained by `unmasked_ca_shift`'s return. Counts
114/98 belong only to its unmasked subset and cannot label all-shared values.
Neither measure is an all-atom RMSD.

The historical combined rule reports 7R2H `recovery_success=true` and
`not-degraded`, despite recovered `F-data=true`: **registered recovery success
with residual fit offset**, not perfect restoration or unanimous threshold
agreement. 6Q01 remains `recovery_success=false`, recovered `FIT-DEGRADED`;
all retained flags/conflicts are preserved. Applied Round 4 fit thresholds
**0.0122/0.0109/0.0054** belong to that historical ISOT analysis. They are not
newly selected criteria or a current QDS grade.

## 2VXN convention group and separate cohort aggregate

The [2VXN Round 9 row](data/negative_control_round9_anis.json) records four
within-estimator null-refinement comparisons:

| Estimator | Deposition R-free | Null-refined R-free | Post-minus-pre |
|---|---:|---:|---:|
| PHENIX | 0.1043 | 0.1257 | +0.0214 |
| Work-fitted bin-rescaled Gemmi | 0.1059 | 0.1279 | +0.0220 |
| REFMAC ISOT | 0.1712 | 0.1590 | −0.0122 |
| REFMAC ANIS | 0.1371 | 0.1501 | +0.0130 |

All are fractions. Gemmi uses `sfcalc --scale-to` then work-fitted 20-bin
post-rescaling, not the raw-FC channel. Work-only **post-rescaling** does not
establish that upstream global scaling was work-only. Native U06 compatibility
and the reciprocal bin-domain convention remain unqualified. The registry's
directly summed matched-radii **R-work** envelope does not apply to these
**R-free** values or to this rescaled estimator. Opposite ISOT/ANIS signs
illustrate convention sensitivity; they do not certify a separate recovery leg
or justify averaging the channels.

The actual Round 9 caller is
[`regen_null`](../../scripts/bench_round9.py), which uses
[`bench_round8.refmac_conv`](../../scripts/bench_round8.py) for both REFMAC
conventions. The matrix pins both files and names these functions separately
from the Round 4 negative-control route. They document the pinned current
source semantics; they do not attest exact historical executable bytes.

The applicability note binds the exact **Independent-code-path R-work offset**
row in the [registry](../thresholds_and_standards.md), including its estimator
and population limits. The matrix separately records the registry's complete
hash at historical revision `70b30e21`. That old whole-file identity does not
assert that unrelated rows in today's registry are unchanged. Verification
checks the applicable row's exact bytes and refuses a changed or duplicated
row, while unrelated registry edits leave this historical context intact.
No criterion is applied to these R-free values.

The [figure ledger](../../data/coscientists/openscientist/slides_2026-12-08_case_series/figures.json)
separately records cohort distribution summaries. Its medians are native PHENIX **0.0033 (22 structures)**,
native Gemmi **0.00365 (22)** and REFMAC ANIS **0.0037 (21)**; common-subset
PHENIX **0.0032 (21)** and Gemmi **0.0030 (21)**. REFMAC lacks 9YGW. Exact
accession lists and selectors remain in the matrix. These n values count
**structures**, not reflections, atoms, trials or agent wins. The verifier
joins membership to subject rows and copies the retained means, medians,
quartiles, minima and maxima in delta-R-free fractions, alongside structure
counts. It neither recalculates those statistics nor pools the four selected
examples.

## Raw-control availability and remaining qualification

Source inspection at **2026-12-12 04:13:56 UTC** did not locate matching Round
4/9 raw control inputs or state endpoints in bounded ignored-inclusive searches
of canonical `data`, `ref`, `.orchestration`, `.temp` and the repository's
`agent-work` tree. Documented `protstruct_bench_inputs` and historical temporary
cache/work paths were absent. Git stores, environments and recovery internals
were excluded; arbitrary filenames, archive contents, other user directories
and other machines were not exhaustively searched. This is bounded absence,
not a claim that artifacts do not exist anywhere. Round 5 agent finals and
Round 10 regenerated perturbations cannot substitute.

Enrollment/input hashes are **source-declared**, not newly observed native
input membership. The complete declaration includes structural CIF and
validation-XML identities where present. REFMAC's deposited structural-CIF
baseline route is not bound by a PDB hash alone; a structural CIF is not a
shared ligand-restraint dictionary. Missing raw endpoints, logs and effective
selections prevent complete historical evaluator-comparison qualification.

This matrix does **not qualify all prospective U10 channels**: `r_work`,
`llg_work`, `molprobity_score`, `bond_rmsz`, `angle_rmsz`, `clashscore` and
`rama_out_percent`. Historical R-work and START clashscore do not qualify every
future endpoint. This is not a global claim that no unparsed log contains those
fields. U06 bin-domain/work-only scaling, U07 endpoint comparability and
conditional T16 readouts remain unqualified by this matrix. DQ01 inputs and
DQ03 profile decisions remain separate. All existing scientific holds remain
unchanged; a successful source check is not study qualification or freeze
approval.
