# What did protein refinement change?

Generated from scripts/adhoc/build_rehearsal_deck_2026_12_12.py and committed retained evidence. See claims.json, sources.json and figures.json.

### S01 — What did refinement change?

Retained protein cases · rehearsal edition · 12 December 2026

Learn to separate a changed model from evidence that it improved.

- Follow 1SAR from its actual starting model.
- Compare two recovery outcomes, then one evaluator change.
- See what the newly recovered file identities establish.

About 30 minutes for structural-biology and scientific-workflow researchers. Promise: after these cases, listeners can identify the model, comparison and evidence behind a refinement claim. Start with 1SAR immediately. Repeat: a score needs its comparison context. The control outcomes and 2VXN sign change were already in the released edition; the new evidence is the baseline identity record. This is an offline rehearsal report, with no new experiment. Keep room lights up and point with labels already in the figures.

Sources: GUIDE, CASE_NUM, CASE_FIX, ROUND4, R4_READOUT, R9, BASEID

### S02 — Start with the model we actually have.

1SAR: actual START, packaged R4, retained R5/R6

1SAR START → R4: Kabsch RMSD 0.4191 Å on 192 matched Cα.

- Read retained coordinate inventory and historical fit rows.
- Keep R7 log claims separate.
- Top: stage identity and historical PHENIX R-free.
- Bottom: direct START-to-R4 coordinate inventory.
- START: The coordinate model actually supplied to refinement.
- R4 / R5 / R6: Separate refinement stages with retained coordinates.
- Kabsch superposition: Rigid-body rotation/translation minimizing matched-atom RMSD.

First named case: 1SAR ribonuclease Sa. The archived data are at 2.50 Å; the deposited reference is 1.80 Å. The actual START is the comparison baseline. Historical PHENIX fit rows lack complete raw-output/effective-selection evidence and do not constitute an independent trajectory. The next figure reads only numerical carriers of the frozen assessment, following the dated correction for R7 attribution.

Sources: CASE_NUM, CASE_FIX

### S03 — 1SAR changed by a measurable amount.

1SAR: coordinate inventory and historical PHENIX fit

192 matched Cα: Kabsch RMSD 0.4191 Å; raw RMSD 0.4229 Å.


Figure: `fig07`. Selected retained stages. R-free is a fraction. Historical fit reports have separate provenance from coordinate measurements.

The panel shows selected retained stages: START, packaged R4, R5 and R6. Retained R2 and R3 intermediates are not shown. Their archived models are data/1sar_round2.pdb and data/1sar_round3.pdb. R7 is an unavailable-coordinate box, with no plotted R-free value. Historical PHENIX values are 0.3956, 0.2116, 0.2104 and 0.2068; no independent before/after fit grade follows. The 192-Cα START-to-R4 comparison is Kabsch-superposed RMSD 0.4191 Å, or raw 0.4229 Å. HOH inventory changes from 0 to 146. These inventory/displacement measurements do not by themselves establish improved model quality.

Sources: CASE_NUM, CASE_FIX

### S04 — 1SAR change is measurable.

1SAR: displacement, inventory, and fit are distinct evidence

Its coordinate comparison and historical fit reports have separate provenance.

- 192 Cα: Kabsch RMSD 0.4191 Å; raw RMSD 0.4229 Å.
- HOH inventory: 0 → 146 in retained START → R4 coordinates.
- Historical PHENIX R-free: 0.3956 → 0.2116.
- R7 coordinates are absent from the retained archive.

Name the evidence type before interpreting direction: inventory and displacement derive from retained coordinates; R-free values are historical PHENIX reports with missing raw-output/effective-selection context. The historical fit reduction is descriptive and has no newly assigned independent quality verdict. The deposited entry does not supply a deposited R-free. The source correction withdraws the old claim that the log certified restored B:97:SO4 or 1,654 heavy atoms.

Sources: CASE_NUM, CASE_FIX

### S05 — Does a small coordinate offset mean recovery?

7R2H and 6Q01: the same Round-4 comparison design

Compare 7R2H and 6Q01 using the same Round-4 design.

- Compare recovered states from the same control round.
- Keep fit and coordinate units in separate panels.
- Left: recovered ΔR-free in three tool channels.
- Right: raw all-shared-Cα RMSD; no pair count available.
- Residual: The offset remaining after recovery, relative to deposition.
- Combined C1 rule: Requires all three tool-specific fit offsets above their historical lines.

Move straight from 1SAR to the paired control panel. Ask the audience whether close coordinates alone would convince them that refinement succeeded; allow a short pause. Each recovered state is compared with its own deposited baseline, separately within each tool. These are two selected native controls, not an agent treatment or a success-rate sample. The all-shared Cα metric is raw, without superposition; its denominator was not retained. It differs from the 1SAR Kabsch comparison. The retained Gemmi estimator uses sfcalc --scale-to plus work-fitted 20-bin post-rescaling. That does not prove upstream scaling was work-only, and the direct-summation R-work envelope does not grade these R-free values. Do not average the three channels into a consensus score.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S06 — Close coordinates can retain different fit offsets.

Recovered 7R2H versus recovered 6Q01; Round 4 only

7R2H is a marginal registered success. 6Q01 remains FIT-DEGRADED.


Figure: `fig06`. Both panels use state versus deposition. Cα RMSD is raw, all shared atoms; its denominator is unavailable.

The paired panel shows the recovered 7R2H and 6Q01 states. The following panels unpack each case's perturbation and recovery. Fit units are fractions; coordinate units are Å. REFMAC is the historical BREF ISOT convention. No line connects fit to RMSD as if they shared a scale. All shared Cα values are 0.0156 Å for 7R2H and 0.0462 Å for 6Q01. The subset n=114/98 is deliberately not reused. A historical success is not a claim that every diagnostic flag cleared; 7R2H F-data remains true.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S07 — The historical rule separates these outcomes.

Round 4 · state minus deposited baseline · REFMAC ISOT

Fit and coordinate displacement give different evidence about recovery.

- 7R2H has raw Cα RMSD 0.0156 Å and a residual fit offset.
- 6Q01 has raw Cα RMSD 0.0462 Å and remains FIT-DEGRADED.
- All-shared Cα count was not retained.
- 114 / 98 count only the unmasked subsets.

The C1 fit-degradation rule required all three offsets above their own historical thresholds. For recovered 7R2H, only PHENIX is below its line; F-data remains true while combined fit_degraded is false. For 6Q01 all three remain above their lines. Preserve recovery_success=true versus false and the historical verdicts. Do not read the selected one-of-two contrast as a cohort rate, or use the unmasked counts as all-shared denominators. The next two panels unpack these already published cases.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S08 — 7R2H recovers with a remaining fit offset.

7R2H: Round-4 perturbation and recovery; d_min = 0.79 Å

Registered recovery with residual fit offset.

- Compare perturbed and recovered states to deposition.
- Read three retained fit channels and coordinate shift.
- Long/short bars show perturbed/recovered offsets.
- Zero is the deposited reference for each measurement.
- ΔR-free: State minus deposited baseline; fraction, within each tool.
- Raw Cα RMSD: All shared Cα displacement; no superposition; Å.
- F-data / C1: Fit warning / combined three-tool fit-degradation rule.

7R2H is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Registered recovery with residual fit offset.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S09 — 7R2H retains a small fit offset after recovery.

7R2H: perturbed → recovered, each versus deposition

PHENIX ΔR-free: +0.2872 → +0.0110.


Figure: `fig04`. ΔR-free: fraction; REFMAC ISOT. Raw all-shared-Cα RMSD: Å, no superposition; pair count not retained.

Registered recovery with residual fit offset. Recorded recovered verdict: not-degraded; recovery_success=true; F-data=true; fit_degraded=false. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S10 — 7R2H passes the historical combined rule.

7R2H: the recorded outcome and its scientific limits

Its recovered fit still differs from the deposited baseline.

- PHENIX is below its historical fit limit.
- Gemmi and REFMAC remain above their limits.
- The combined rule does not call this fit-degraded.
- A residual fit warning remains.

The classification is reproduced as historical registration evidence; no current criterion binding or new universal quality grade is added. Round 4 reports five registered successes but identifies two as missing-REFMAC fallback artifacts. Its three genuine but marginal examples include 7R2H. We select 7R2H because all three fit channels are present, and contrast it with 6Q01's partial recovery. Neither a small coordinate RMSD nor a favorable label alone establishes complete repair. Recorded fields: recovery_success=true; recovered verdict not-degraded; F-data=true; fit_degraded=false. These historical fields remain unchanged.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S11 — 6Q01 retains fit degradation after recovery.

6Q01: Round-4 perturbation and recovery; d_min = 0.85 Å

Partial recovery with residual fit degradation.

- Compare perturbed and recovered states to deposition.
- Read three retained fit channels and coordinate shift.
- Long/short bars show perturbed/recovered offsets.
- Zero is the deposited reference for each measurement.
- ΔR-free: State minus deposited baseline; fraction, within each tool.
- Raw Cα RMSD: All shared Cα displacement; no superposition; Å.
- F-data / C1: Fit warning / combined three-tool fit-degradation rule.

6Q01 is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Partial recovery with residual fit degradation.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S12 — 6Q01 leaves a larger fit offset.

6Q01: perturbed → recovered, each versus deposition

PHENIX ΔR-free: +0.2762 → +0.0341.


Figure: `fig05`. ΔR-free: fraction; REFMAC ISOT. Raw all-shared-Cα RMSD: Å, no superposition; pair count not retained.

Partial recovery with residual fit degradation. Recorded recovered verdict: FIT-DEGRADED; recovery_success=false; F-data=true; fit_degraded=true. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S13 — 6Q01 exceeds all three historical fit limits.

6Q01: the recorded outcome and its scientific limits

The coordinates approach deposition while the fit remains offset.

- PHENIX/Gemmi/REFMAC offsets: +0.0341/+0.0351/+0.0239.
- All three remain above their own historical fit limits.
- Coordinate displacement falls to 0.0462 Å.
- Historical outcome: FIT-DEGRADED.

6Q01 retains recovery_success=false and recovered FIT-DEGRADED under the original Round-4 registration. All three recovered ΔR-free channels exceed their own historical C1 lines. The reduction in raw coordinate displacement is partial recovery, not a fit-restoration pass. This selected illustration does not estimate a cohort success rate or establish agent superiority. No current criterion binding or new universal quality grade is added. Recorded fields: recovery_success=false; recovered verdict FIT-DEGRADED; F-data=true; fit_degraded=true. These historical fields remain unchanged.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S14 — Now change the evaluator convention.

2VXN null control: REFMAC ISOT versus ANIS

For the same 2VXN case, REFMAC changes the sign of ΔR-free.

- Pair the 21 evaluable REFMAC null-control subjects.
- Compare ISOT and ANIS ΔR-free.
- Follow each structure's line between conventions.
- Locate 2VXN crossing the zero-change line.
- ADP: Atomic displacement parameter describing positional spread.
- ISOT: Isotropic displacement-parameter convention.
- Paired line: The same structure observed under both conventions.

2VXN is a named example with an actual convention contrast. ISOT and ANIS must not be pooled as one REFMAC instrument. This retained control example differs from the unresolved causal decomposition of the later 1SAR START clashscore difference. A mechanism established in one experiment does not transfer to another observable.

Sources: F03, R9

### S15 — The same case changes sign within REFMAC.

Paired Round-9 REFMAC null ΔR-free, n=21

2VXN: ISOT ΔR-free −0.0122; ANIS ΔR-free +0.0130.


Figure: `fig03`. The same 21 subjects are paired; 9YGW is absent. Sign agreement with PHENIX/Gemmi rises from 17/21 to 20/21.

Reused Figure 3. The figure's sign-agreement fractions concern the paired null-control comparison, not agent win rates. Keep the ordinate as fractional ΔR-free and the two REFMAC conventions separate.

Sources: F03

### S16 — Each convention needs its own baseline.

2VXN null endpoint minus deposition · R-free fractions

The two deltas compare different convention-matched endpoint pairs.

- REFMAC ISOT: 0.1712 → 0.1590; Δ = −0.0122.
- REFMAC ANIS: 0.1371 → 0.1501; Δ = +0.0130.
- ISOT uses isotropic atomic displacement parameters.
- ANIS preserves deposited anisotropy on both sides.

Explain ADPs aloud: atomic displacement parameters describe the spread of an atom's position. Isotropic treatment uses a spherical description and collapses deposited ANISOU; anisotropic treatment retains directional information on both sides. This existing result is a same-case, within-REFMAC comparison, with its own baseline and endpoint for each convention. PHENIX is 0.1043→0.1257 (+0.0214); Gemmi is 0.1059→0.1279 (+0.0220), each within its own estimator. The panel covers 21 paired structures; 9YGW is unavailable for REFMAC. Directional agreement 17/21→20/21 is not an agent win rate or independent quality grade. The separate 2VXN recovery leg retains its third-opinion stand-down. The 1SAR clashscore discrepancy remains unresolved.

Sources: CORR, R9, R11_HOLD

### S17 — What did the recovered baseline files add?

New evidence · exact whole-file identity for 12 retained files

The hashes identify available baselines; they do not recover an entire trajectory.

- Compare four file roles for each of three cases.
- Track later MTZ versions separately.
- Each cell is a file-identity result.
- The labelled MTZ cells identify later Round 8 files.
- Identity match: Same whole-file SHA-256 as the historical reference.
- MTZ: The file holding reflection data and associated columns.

This is the actual addition since the released case deck: the December 12 identity record. The four roles are model PDB, MTZ, structural CIF and validation XML; the CIF is not a ligand-restraint dictionary. A whole-file identity match confirms the retained bytes against a historical declaration. It does not parse the scientific contents, verify reflection membership or produce an independent measurement. The next panel is a compact view of all twelve recorded comparisons.

Sources: BASEID, BASEGAP

### S18 — Ten files match their historical references.

2VXN 4/4 · 7R2H 3/4 · 6Q01 3/4 · whole-file identity only

The two MTZ mismatches are identified as later Round 8 versions.


Figure: `fig10`. File identity does not establish refinement benefit, reflection-domain retention or a complete trajectory.

Read the 2VXN row first: its PDB and MTZ match direct Round-9 declarations; structural CIF and XML match enrollment declarations. For 7R2H and 6Q01, the PDB/CIF/XML match enrollment references used by the Round-4 matrix, not authenticated execution-time Round-4 hashes. Each MTZ matches a later Round-8 post-write hash. The Round-6 hash recorded after column stripping matches the Round-8 pre-write hash. The MTZ hash from before stripping is missing, so this chain cannot be linked to Round 4. Historical refined endpoints were not located in the bounded search. All scientific-admission, endpoint and study-qualification flags remain false.

Sources: BASEID, BASEGAP

### S19 — The recovered files establish baseline identity.

The remaining gaps belong to the historical trajectory

Ten file matches make the baseline evidence more specific.

- 2VXN model and MTZ match the Round-9 declarations.
- 7R2H / 6Q01 MTZs belong to later Round 8.
- The MTZ hash from before column stripping is missing.
- Historical refined endpoints remain unlocated.

The missing endpoints are the Round-4 perturbed/recovered models for 7R2H and 6Q01 and the Round-9 regenerated 2VXN endpoint. Absence is bounded by the recorded cache/project/agent-work/temporary-path search, which included ignored files; archive contents, Git object stores and unrelated directories were unsearched. This is not a global absence claim. The earlier qualification matrix remains an exact snapshot of its pending-review state at authoring; the merged December 12 identity record supplies the later file-availability update. QUAL_CURRENT identifies the corrected method/provenance qualification at a separate landed revision. Those corrections do not change these file matches or endpoint-search limits. Neither hashes nor stored directional agreement closes independent-oracle, population or full-trajectory qualification.

Sources: BASEID, BASEGAP, QUAL, QUALDATA, QUAL_CURRENT

### S20 — Where do these controls sit in the population?

Enrolled extreme-resolution X-ray controls

The retained cohort contains 22 extreme-resolution native controls.

- Inspect the 22 enrolled control structures.
- Compare actual d_min with stored stratum labels.
- Each point is one enrolled structure.
- Compare the actual cutoff split with stored labels.
- d_min: High-resolution diffraction limit, in ångströms (Å).
- Enrolled set: The retained structures admitted to this control series.
- Stratum label: The inherited sampling label, not a recomputed cutoff.

The named recovery cases come from this actual enrolled 22-protein control set. Actual resolution and inherited labels are separate fields. The original scientific pin f3cfad3 and December label-layout derivative are preserved. This is narrow extreme-resolution control coverage, not a representative agent-benefit cohort.

Sources: F01, COHORT

### S21 — These controls occupy a narrow resolution range.

22 enrolled structures; actual d_min versus stored stratum

The observed range is 0.79–1.00 Å.


Figure: `fig01`. 2026-12-08 label-layout derivative. Actual d_min: 15 ≤0.90 Å / 7 >0.90 Å; stored stratum: 20 true / 2 false.

Figure 1 label-layout derivative dated 2026-12-08. The November builder is pinned at 638682d7; its scientific inputs remain at f3cfad3. Only the two Panel A stratum labels are wrapped onto separate stratum, T/F, and count lines. The original PNG and manifest stay unchanged; this derivative has its own output digest. Every scientific manifest field is checked against the historical record. The source manifest gives median d_min 0.895 Å and all 22 accession identities. Point positions express actual resolution. The stored Boolean stratum is inherited enrollment metadata. Do not describe the 20/2 label split as the actual resolution split.

Sources: F01, COHORT, F01BUILD

### S22 — Coverage belongs in every generalization.

Extreme-resolution controls and prospective tier coverage

The control set is useful within its observed domain.

- 22 controls span 0.79–1.00 Å.
- Actual resolution splits 15 / 7 at 0.90 Å.
- This set does not establish four-tier coverage.

Ask the room: if every point lies near atomic resolution, what claim can this support about a lower-resolution refinement? Wait briefly for responses. The answer is a scope limit, not a reason to discard the controls. The prospective profile-development coverage remains a separate requirement under issue 1047.

Sources: F01, PROFILE

### S23 — How much drift occurs without deliberate damage?

Round-9 null refinement and ΔR-free

The null protocol supplies a comparison distribution for these controls.

- Re-evaluate regenerated null changes through three paths.
- Keep the REFMAC ANIS convention explicit.
- Positive values mean a larger residual than baseline.
- Each point is one structure; compare full distributions.
- Null refinement: Refinement starting from an already refined reference.
- ΔR-free: Post minus deposited-baseline R-free; a fraction.
- ANIS: REFMAC convention applying anisotropic displacement parameters.

R-free is a fractional residual, not a percentage point unless explicitly converted. These distributions compare post-refinement values against the deposited baselines used by the historical control protocol. The tools' sample counts differ: PHENIX and Gemmi have 22, REFMAC ANIS has 21 because 9YGW is unevaluable on that path.

Sources: F02, R9

### S24 — Small median shifts still have a distribution.

Round-9 null ΔR-free; PHENIX, Gemmi, REFMAC ANIS

Read the tails and named exceptions alongside the center.


Figure: `fig02`. Median ΔR-free: +0.00330 / +0.00365 / +0.00370; n=22 / 22 / 21. REFMAC excludes 9YGW.

Reused Figure 2, pinned to the historical scientific sources. The three medians are PHENIX, Gemmi and REFMAC ANIS in that order. Each path retains its own model/data calculation conventions. The distribution is a control result in this domain; it does not supply an unconditional cross-tool offset band or prove the quality of a new target.

Sources: F02

### S25 — Keep unavailable cases in the accounting.

Round-9 sample sizes and instrument-specific null behavior

A missing tool result changes coverage, not the target list.

- PHENIX and Gemmi: 22 targets each.
- REFMAC ANIS: 21; 9YGW remains unavailable.
- Tool agreement does not replace a quality assessment.

The plot does not hide 9YGW by pretending every path has n=22. Coverage is metric- and context-specific. These control measurements motivate checking conventions; they are not independent evidence for every prospective score or a universal comparison threshold.

Sources: F02, GUIDE

### S26 — Return to 1SAR: which atoms enter the calculation?

1SAR: START diagnostics and R4 output disclosure

START contact selections and R4 output inventories are separate observations.

- START: native atom-population diagnostic.
- R4: written PDB/mmCIF atom census.
- R5/R6: retained coordinates, no new diagnostic here.
- R7: log claims without retained coordinates.
- T05: The geometry-validation task in this harness.

After the recovery controls, return to 1SAR. The START diagnostic concerns scoring populations; the R4 disclosure concerns written output formats. Neither repairs the missing raw provenance of historical fit rows, supplies an R4/R5/R6 diagnostic trajectory, or recovers R7 coordinates. This separation is the same subject-first discipline used in the named recovery figures.

Sources: CASE, OLD1SAR, TOOLS

### S27 — Inspect the atoms that actually enter the score.

Retained START-only native T05 contact-population diagnostic

Prepared atoms, selected atoms, and the score denominator can differ.

- Capture standalone and PHENIX CLI-equivalent START calls.
- Retain native populations, counts, flags, and raw outputs.
- Compare selected counts separately from denominators.
- Read 93 / 94 serious label pairs with the count rules.
- Prepared population: Atoms after the pipeline's hydrogen preparation.
- Selected population: Prepared source/target keys admitted by native masks.
- Clashscore: Serious label-pair count per 1,000 denominator atoms.

The START population diagnostic predates this rehearsal. T05 is the harness geometry-validation task; this panel concerns contact scoring. The same prepared-atom count can conceal different selected atoms. This is one exact START subject, not a START-to-final diagnostic trajectory. Preserve actual producer identities, shared Probe lineage and the explicit lack of independent-oracle admission.

Sources: POP

### S28 — Equal denominators can hide different selections.

1SAR START: standalone Reduce/Probe versus PHENIX CLI-equivalent

Selected atoms: 2,882 / 2,884. Score denominators: 2,884 / 2,884. Serious label pairs: 93 / 94.


Figure: `fig08`. START-only diagnostic. Clashscores 32.246879 / 32.593620; differing inputs, masks, and H coordinates prevent causal attribution.

The pair order is standalone then PHENIX. Standalone native count 2,882 is a supplemental membership check; the legacy occupancy-unfiltered scoring denominator remains 2,884. PHENIX native count 2,884 is its score denominator. Source and target selections each have these counts. The excluded standalone keys are CYS B72 SG and its preparation-added HG, both occupancy 0.30; the retained masks are ogt33 and ogt1. They are prepared-input nodes, not generated phantom nodes. These facts establish a selection difference, not the cause of the full score difference.

Sources: POPRAW, POPCMP

### S29 — This diagnostic exposes the comparison's limits.

START population identity, shared Probe lineage, and causal boundaries

The population evidence is replayable; the score difference is not causally decomposed.

- Equal totals do not prove equal denominator rules.
- Prepared inputs, contact definitions, and H coordinates differ.
- Both routes use Probe, so this comparison is not an independent cross-check.
- No R4/R5/R6 trajectory or scientific admission follows.

Both records retain independent_oracle=false. The distinct executables share Probe source lineage. Equal H/D keys do not imply equal H coordinates. causal_decomposition_established and scientific_comparison_admitted remain false. The owned three-oxygen control checks generated-node retention and ambiguous label grouping; it is an implementation control, not another protein result. Failed START Attempts 01–03 remain failed and preserved.

Sources: POP, POPCMP

### S30 — A written model is one view of the calculation.

R4 hydrogen disclosure: MAKE HYDR All / HOUT No

A hydrogen-free PDB does not establish a hydrogen-free structure-factor calculation.

- Inspect retained R4 Attempt-03 and Attempt-04 outputs.
- Keep their distinct producer identities visible.
- Compare PDB and mmCIF heavy/H atom counts.
- Treat internal active-scatterer population as unproven.
- Riding hydrogen: A hydrogen positioned by its parent-atom geometry.
- Output census: Counts of atoms written to a particular file.
- Active scatterer: An atom contributing to the internal structure-factor calculation.

The selected policy is Keep defaults, disclose. Under MAKE HYDR All / HOUT No, riding hydrogens contribute to structure factors while the written PDB is H-free. HOUT No is an output policy, not proof of an H-free internal calculation. Attempt 03 used installed CCP4 REFMAC5 5.8.0431; Attempt 04 used the separately identified instrumented producer. Neither diagnostic is scientifically admitted.

Sources: HOUT, HPOL

### S31 — The two output formats contain different atom populations.

1SAR R4 Attempt-03 and Attempt-04 file censuses

Each PDB: 1,641 heavy atoms, 0 H/D. Each mmCIF: 1,641 heavy atoms plus 1,394 H.


Figure: `fig09`. Each mmCIF has 3,035 atom-site rows and 0 D. Written counts do not prove the internal active-scatterer population.

The disclosure census is identical in count across the two retained attempts, but the producer identities remain different. Each mmCIF contains 1,394 H rows: 1,326 occupancy tokens are 1.000 and 68 are 0.000. Those tokens alone do not establish the internal active-scatterer census. Both scientific_admission fields are false and internal_active_scatterer_population_proven is false. This figure is arithmetic on the retained disclosure evidence, not a new native run.

Sources: HOUT

### S32 — Output disclosure leaves an open question.

Written hydrogen counts and held REFMAC admission

Keep file population, internal calculation, and scientific admission separate.

- Policy remains Keep defaults, disclose.
- PDB and mmCIF counts describe written outputs.
- Internal active-scatterer population remains unproven.
- Both diagnostics remain scientifically unadmitted.

The December disclosure obligation has shipped in repository source. That delivery is narrower than independent REFMAC admission or a complete refinement trajectory. The new START T05 diagnostic concerns a different subject and measurement; it cannot close the held R4 REFMAC gates.

Sources: HOUT, HPOL

### S33 — The pilot lost part of its comparison domain.

1SAR one-cycle reporting pilot · selected reflection-retention audit

An unchanged free-set count did not establish retention.

- Eligible input: 7,228. Eligible output: 7,217.
- Free observations: 723 → 723; 11 work HKLs invalidated.
- 14 added rows are empty in the selected F / SIGF / flag triplet.
- Retention status: not_preserved.

This is the December 9 one-cycle START reporting pilot, distinct from historical R4/R5/R6 and unretained R7. HKL identifies a reflection. The canonical audit's domain includes finite F, including zero or negative values, finite positive SIGF and explicitly encoded flags. The work count changed 6505→6494 while free remained 723. The fourteen added all-NaN rows refer only to selected F-obs, SIGF-obs and R-free-flags, not every column in the combined exported MTZ. Surviving-intersection agreement and an unchanged free count do not establish retention of the input domain. This finding blocks a benefit inference from this pilot.

Sources: PILOT, PILOTRUN

### S34 — A completed process can still fail the scientific check.

Keep native execution, report collection and reflection retention separate

The reporting path recovered; the scientific limitation stayed visible.

- Native run: return 0; original outer collector: return 2.
- Corrected offline replay: return 0, without a native retry.
- The original outcome and corrected replay are both retained.
- Reflection retention remains not_preserved.

The original collector reported that the persisted report contradicted replayed evidence. The diagnosed issue was a tuple-versus-JSON representation mismatch in collector-owned report handling. Corrected offline replay reproduced the persisted report without a new native execution. That operational repair did not modify the canonical retention implementation or its scientific result. Installed Python, CLI and read-only MCP acceptance concerns the reporting interface; no PHENIX agent controller ran. Hashes and process receipts do not attest the loaded runtime or establish independent refinement benefit. Do not splice this pilot output into the historical 1SAR fit sequence.

Sources: PILOT, PILOTRUN

### S35 — A score needs its comparison context.

The named cases expose four different evidence requirements

Keep model, baseline, estimator and selected population attached to the number.

- 1SAR: distinguish measured coordinates from reported fit.
- 7R2H / 6Q01: distinguish displacement from fit recovery.
- 2VXN: state both convention-matched endpoints.
- The pilot: retain the full input reflection domain.

Cycle the recurring phrase here. The source-bound manuscript table provides the editorial claim map for the existing panels; it is archived at its exact pending-review commit without changing its status. The later baseline identity record updates file availability only. These cases teach how to scope a claim rather than supplying a general agent-benefit estimate. Treat PHENIX, the retained Gemmi estimator, REFMAC, contact scoring and coordinate displacement as distinct measurements with their own selections and provenance.

Sources: MANUSCRIPT, BASEID, PILOT

### S36 — The next claim needs specific missing evidence.

Trajectory, independent measurement and population coverage

The evidence gaps are concrete enough to plan the next comparison.

- Recover the exact historical endpoints and MTZ lineage.
- Match reflection selections and estimator conventions.
- Obtain applicable independent measurements.
- Keep 1SAR separate from the unresolved 1NAR case.

Use QUAL_CURRENT and QUALDATA_CURRENT for current method/provenance qualification. The archived QUAL/QUALDATA preserve the earlier source version. The matrix distinguishes endpoint identity, effective settings, scientific populations, runtime and independent evidence. Matching baselines does not complete those categories. For 7R2H/6Q01 the missing MTZ hash from before column stripping prevents a link to Round 4; for 2VXN the regenerated endpoint is unlocated. For historical 1SAR, original raw fit outputs and effective selections remain incomplete, and R7 coordinates are not retained in the archive. 1NAR is a distinct unresolved case and must not inherit 1SAR evidence. Prospective agent-versus-baseline population work needs its own approved enrollment and comparison design; this rehearsal does not start it or release any hold.

Sources: QUAL_CURRENT, QUALDATA_CURRENT, BASEID, BASEGAP

### S37 — Make the next report easy to audit.

Reuse the retained panels, claim map and exact source identities

Another reader should be able to tell what was compared without guessing.

- Name the actual starting model and each retained endpoint.
- State units, atom or reflection selection, and producer.
- Show unavailable evidence beside the supported claim.
- Keep operational success and scientific benefit separate.

This is a reporting recommendation supported by the worked examples, not a new readiness or scientific-admission claim. The deck retains original panel bytes, source dates, numerical summaries and historical verdicts. QUAL_CURRENT records the corrected method and producer provenance; its archived predecessor is retained separately. The deck also provides a slide-by-slide source and claim manifest so that future editorial changes remain reviewable. Ask the audience which missing observation would most change their interpretation of one case. Use the final contributions slide during discussion. Suggested pacing: 1SAR 3 minutes, controls 7, 2VXN 3, baseline identity 3, cohort/null 3, diagnostics 5, pilot and implications 6.

Sources: MANUSCRIPT, QUAL_CURRENT, PILOTRUN

### S38 — Contributions.

An auditable case report for each named comparison

Each claim points to its model, comparison and remaining evidence gap.

- Named cases connect each number to its model and baseline.
- Original panels, source hashes and claim links are retained.
- Missing endpoints and failed retention remain visible.

Keep this slide visible for questions. Repeat: a score needs its comparison context. The concrete contribution is an auditable case report: another reader can locate the model and baseline, identify the measurement, and see what evidence is still missing. The scientific observations and control panels were retained before this rehearsal; the new evidence is the December 12 file-identity record. No agent superiority, universal evaluator offset, independent fit trajectory or complete population qualification follows. Final words: Each claim in this case report can be traced to the comparison that supports it.

Sources: MANUSCRIPT, BASEID, PILOT

