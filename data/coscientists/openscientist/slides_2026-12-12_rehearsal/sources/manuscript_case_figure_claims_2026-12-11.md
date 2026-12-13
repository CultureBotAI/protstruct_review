# Manuscript figure and claim table — retained refinement cases

The retained cases support a manuscript about baseline identity, measurement
conventions and the distinction between coordinate recovery and experimental
fit. The images below come from the released
[38-slide case series](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/presentation.pdf).

Figure and claim IDs resolve in the [figure data](../../data/coscientists/openscientist/slides_2026-12-08_case_series/figures.json)
and [claim ledger](../../data/coscientists/openscientist/slides_2026-12-08_case_series/claims.json).
The [source ledger](../../data/coscientists/openscientist/slides_2026-12-08_case_series/sources.json)
supplies each source ID's path, commit, hash and selector.

## Main figure sequence

| Existing panel / claim | Baseline, endpoint and retained measurement | Supported manuscript statement | Principal limitation |
|---|---|---|---|
| **1SAR: fig07**, S05–S07. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig07.png). `CASE_1SAR`. | Actual START `data/1sar.pdb` → packaged R4 `data/1sar_final.pdb`. **192 matched Cα**: Kabsch RMSD **0.4191 Å**, raw RMSD **0.4229 Å**. HOH oxygen inventory **0→146**. Historical PHENIX R-free: START **0.3956**, R4 **0.2116**, R5 **0.2104**, R6 **0.2068**, in fractions. | “The retained 1SAR models show coordinate displacement and increased water inventory. Historical PHENIX reports record lower R-free across the retained stages.” | Coordinate measurements and reported fit have different provenance. Complete original raw-output and effective-selection evidence is unavailable for the fit sequence. Independent fit improvement remains unestablished. Packaged final is R4. R7 coordinates are absent from the retained archive and have no plotted point. |
| **Control population: fig01**, S08–S10. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig01.png). `C04`. | **22 enrolled controls**, resolution **0.79–1.00 Å**. Actual split: **15** at or below 0.90 Å, **7** above. Inherited stored stratum labels: **20/2**. | “The retained native-control cohort samples extreme-resolution structures.” | These are control structures. Four-tier development coverage and agent performance remain unassessed. Keep the actual resolution partition separate from the inherited labels. Fig01's December derivative changes label wrapping only. |
| **Null drift: fig02**, S11–S13. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig02.png). `C05`. | Round-9 regenerated null endpoint **minus deposition**, within each estimator. Median ΔR-free: PHENIX **+0.00330**, Gemmi **+0.00365**, REFMAC ANIS **+0.00370**, in fractions. Structure counts **22/22/21**. REFMAC lacks 9YGW. | “The retained null-refinement protocol produces small positive median fit shifts with estimator-specific distributions.” | Native group sizes differ. The common subset contains 21 structures. These distributions do not establish a universal cross-tool offset or a quality grade for a new target. |
| **2VXN / ADP convention: fig03**, S14–S16. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig03.png). `C06`. | Null endpoint minus deposition on **21 paired REFMAC-measurable structures**. 2VXN ΔR-free: REFMAC **−0.0122 ISOT**, **+0.0130 ANIS**, PHENIX **+0.0214**, Gemmi **+0.0220**, in fractions. Cohort sign agreement with PHENIX/Gemmi: **17/21→20/21**. | “Changing the ADP convention reverses the sign of REFMAC ΔR-free for 2VXN and increases directional agreement on the common subset.” | ISOT collapses deposited ANISOU. ANIS preserves it on both sides. The agreement counts describe measurement direction. They establish neither agent win rates nor a quality verdict. The separate 1SAR clashscore discrepancy remains unresolved. |
| **7R2H recovery: fig04**, S17–S19. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig04.png). `CASE_7R2H`. | Round 4, one **0.79 Å** control. Perturbed and recovered states each use **deposition** as baseline. Exact values follow below. | “7R2H met the historical registered recovery rule while retaining a fit offset.” | Three fit channels are present with no recorded conflicts. Historical `not-degraded` and `recovery_success=true` coexist with **F-data=true**. C1 required all three offsets above their own historical thresholds to declare fit degradation. Preserve this marginal-success qualification. |
| **6Q01 recovery: fig05**, S20–S22. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig05.png). `CASE_6Q01`. | Round 4, one **0.85 Å** control. Both states use the same deposited-baseline definition. | “6Q01 recovered much of its coordinate placement while retaining fit degradation under the historical rule.” | Recovered `FIT-DEGRADED` and `recovery_success=false` remain explicit. The perturbed F-geom flag stands down because cctbx worsening and REFMAC zBOND improvement disagree. Later regenerated perturbations belong to separate experiments. |

## Exact recovery measurements

[Fig06](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig06.png)
(S23–S25, `CASE_RULE_CONTEXT`) compares the recovered cases.
The source is [Round-4 rows](data/negative_control_round4_recover.json),
selected by `pdb_id=7R2H|6Q01`, then `perturbed|recovered`.
Every ΔR-free is **state minus deposited baseline**, in fractions, separately
within each tool. RMSD is **raw, without superposition**, over all shared Cα
atoms relative to deposition.

| Case / state | PHENIX ΔR-free | Gemmi ΔR-free | REFMAC ΔR-free | Raw all-shared-Cα RMSD (Å) |
|---|---:|---:|---:|---:|
| 7R2H / perturbed | +0.2872 | +0.2863 | +0.2766 | 0.2769 |
| 7R2H / recovered | +0.0110 | +0.0110 | +0.0119 | 0.0156 |
| 6Q01 / perturbed | +0.2762 | +0.2761 | +0.2341 | 0.2417 |
| 6Q01 / recovered | +0.0341 | +0.0351 | +0.0239 | 0.0462 |

The all-shared-Cα count was **not retained** by
[`unmasked_ca_shift`](../../scripts/bench_negative_control.py).
**114 (7R2H)** and **98 (6Q01)** count only the unmasked subset.
They cannot label the all-shared RMSDs. The control RMSDs also use a different
alignment convention from the Kabsch-superposed 1SAR value.

The fit channels are PHENIX `model_vs_data`, the retained Gemmi calculation
and REFMAC. Round-4 REFMAC uses historical **BREF ISOT**. The Round-9 ANIS
convention does not apply to these recovery rows. The summary panels do not
enumerate free-reflection HKL membership or counts. Matching structure counts
alone cannot establish matching reflection domains.

Non-cctbx implementations provide cross-tool evidence under the retained model,
data and estimator conventions. PHENIX cannot independently grade its own
refinement. Shared methods and inputs limit any broader independence claim.
The [historical readout](negative_control_round4.md) and source IDs
`SHIFT_METHOD`, `C1_METHOD`, `R4_CONV` retain that context.

The two cases illustrate distinct outcomes. They do not estimate a success
rate. The five historical registered successes include two missing-REFMAC
fallback artifacts, **9YGW and 8R5K**. Neither is used as a success exemplar.
These registered outcomes supply no new criterion binding or agent-superiority
claim.

## Supporting diagnostic panels

| Existing panel | Retained measurement and denominator | Supported statement / principal limitation |
|---|---|---|
| **START contact populations: fig08**, S27–S29. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig08.png). `C12`, `C13`. | Each path has **2,884 prepared atoms** and **1,386 H/D keys**. **Standalone Reduce/Probe: source 2,882, target 2,882. PHENIX CLI-equivalent: source 2,884, target 2,884.** Score denominators are **2,884 for each path**. Serious label pairs are **93 standalone / 94 PHENIX**, giving **32.246879 / 32.593620 pairs per 1,000 denominator atoms**. | “The retained START diagnostic identifies a specific selection difference.” CYS B72 SG and preparation-added HG have occupancy **0.30** and differ under `ogt33` versus `ogt1`. They are prepared-input nodes. Standalone's legacy score denominator is occupancy-unfiltered. Shared Probe lineage, differing H coordinates, inputs and masks leave independent-oracle agreement and whole-score causality unestablished. Scientific comparison remains unadmitted. |
| **R4 written hydrogen inventory: fig09**, S30–S32. [Image](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures/fig09.png). `C14`. | Each Attempt-03/04 PDB: **1,641 heavy atoms, 0 H/D**. Each mmCIF: **3,035 atom-site rows = 1,641 heavy + 1,394 H**, no D. H occupancy tokens: **1,326 at 1.000**, **68 at 0.000**. These count written records per output. | “The paired written formats expose different hydrogen populations.” Attempt 03 used installed REFMAC5 5.8.0431. Attempt 04 used a distinct instrumented producer. These outputs are not biological replicates. Written counts and occupancy tokens do not establish internal active scatterers. Both scientific-admission fields remain false. |

## Source route for manuscript review

- **1SAR**: `CASE_NUM` selects
  [assessment JSON](data/refinement_assessment_1sar_and_controls_2026-10-18.json)
  `case_study_1sar` provenance, coordinate changes and trajectory fields.
  [Source corrections](refinement_assessment_source_corrections_2026-11-09.md)
  identify excluded erroneous frozen prose. `CASE_1SAR.values` retains exact
  START/R4/archive hashes and the separate R5/R6 archive members.
- **Controls**: [enrollment](data/negative_control_round2_enrolled.json)
  (`COHORT`), [Round-9 null/ISOT/ANIS rows](data/negative_control_round9_anis.json)
  (`R9`) and [Round-4 recovery rows](data/negative_control_round4_recover.json)
  (`ROUND4`) bind the actual populations and endpoints.
- **Diagnostics**: [START population results](1sar_t05_native_population_results_2026-12-06.md)
  (`POP`, `POPRAW`, `POPCMP`) and
  [R4 output census](../../data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json)
  (`HOUT`, `HPOL`) retain different subjects and producers.
- **Version and image identity**: [v0.1.0b1](https://github.com/CultureBotAI/protstruct_review/releases/tag/v0.1.0b1)
  is at `add4cea53e38124e5edc572cfd4e3be523e1723f`.
  Case-source pins remain `f7123983`, inherited December inputs
  `638682d7`, and original November figure scientific inputs `f3cfad32`.
  The source ledger supplies full commits. [Rendered image hashes](../../data/coscientists/openscientist/slides_2026-12-08_case_series/rendered/figures_manifest.json)
  identify the linked panels. Layout and release dates do not change measurement
  dates.
