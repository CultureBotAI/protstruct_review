# Assessing protein refinement through named cases

Generated from build_deck.py and committed retained evidence. See claims.json, sources.json and figures.json.

### S01 — Assessing protein refinement.

1SAR, 7R2H, and 6Q01 in their retained comparison context

You will be able to tell which refinement claims the retained evidence supports, and what each stronger claim needs.

- Follow the model: 1SAR.
- Compare recovery: 7R2H and 6Q01.
- Check conventions: 2VXN and 22 native controls.

Opening promise: listeners will learn to separate coordinate change, experimental fit and historical recovery labels using named cases. This dated derivative preserves the original 38-slide package. The main comparison is 7R2H registered recovery with residual offset versus 6Q01 partial recovery; 1SAR teaches subject identity. The separate 1NAR question remains outside this retained evidence. Audience and 30–40 minute duration remain editorial defaults. Keep the room lights up; use figure labels rather than a laser pointer.

Sources: GUIDE

### S02 — Ask three separate questions.

Measurement agreement · model suitability · change from the actual input

Agreement, suitability, and improvement need different evidence.

- Do implementations measure the same thing?
- What supports this model's intended use?
- What improved or regressed from its actual input?

First part: decide what question is being answered. Agreement on the same observable does not establish accuracy or benefit. A suitable final model may still have improved little; a large movement may be damaging. The relevant before/after baseline is the model supplied to refinement. A deposited structure is a reference and is the baseline only when it actually served as the input.

Sources: GUIDE

### S03 — Keep the evidence attached to the number.

Subject identity, selections, provenance, and independent coverage

A score needs its comparison context.

- Exact model and experimental inputs
- Producer, settings, and eligible population
- Raw output, failures, and unavailable evidence
- Independent checks of the same claim

The repository binds observations to exact subjects and retains limitations in the report. Shared code or reference data can limit independence even when executable names differ. A cctbx-only observation needs its explicit coverage qualification; it cannot grade PHENIX by itself. The deposited entry or publication provides a tiebreaker only for the corresponding reference claim.

Sources: GUIDE, RULES

### S04 — Different checks see different features.

Experimental fit, stereochemistry, displacement, and local sites

Choose a measurement for the question and retain its assumptions.

- Fit: model versus reflections or maps
- Geometry: contacts, conformations, restraints
- Change: matched coordinates and local sites
- R-free: Reflection residual on a held-out test set.
- RMSD: Root-mean-square deviation in the stated units.
- C-alpha (Cα): Protein backbone alpha-carbon atom; a stated coordinate selection.

The case series uses fit and displacement together while retaining the broader measurement taxonomy. Contact analysis, conformation classification and restraint deviations answer different questions. Reduce/Probe do not themselves supply Ramachandran or rotamer classifications. Historical A/B/C bond-library and rotamer cohort figures remain intact in the original package; they are not additional arms of this named-case contrast.

Sources: TOOLS, GEOM

### S05 — Follow the actual model.

1SAR: actual START, packaged R4, retained R5/R6

The file called final is round four; each later claim needs its own subject.

- Read retained coordinate inventory and historical fit rows.
- Keep R7 log claims separate.
- Top: stage identity and historical PHENIX R-free.
- Bottom: direct START-to-R4 coordinate inventory.
- START: The coordinate model actually supplied to refinement.
- R4 / R5 / R6: Separate refinement stages with retained coordinates.
- Kabsch superposition: Rigid-body rotation/translation minimizing matched-atom RMSD.

First named case: 1SAR ribonuclease Sa. The archived data are at 2.50 Å; the deposited reference is 1.80 Å. The actual START is the comparison baseline. Historical PHENIX fit rows lack complete raw-output/effective-selection evidence and do not constitute an independent trajectory. The next figure reads only numerical carriers of the frozen assessment, following the dated correction for R7 attribution.

Sources: CASE_NUM, CASE_FIX

### S06 — The retained stages define the claim.

1SAR: coordinate inventory and historical PHENIX fit

START and packaged R4 can be compared; R7 has no retained coordinates.


Figure: `fig07`. R-free is a fraction. Fit values are historical PHENIX reports; coordinate inventory and RMSD have separate provenance.

The figure shows START/R4/R5/R6 only as retained coordinate stages. R7 is an unavailable-coordinate box, with no plotted R-free value. Historical PHENIX values are 0.3956, 0.2116, 0.2104 and 0.2068; no independent before/after fit grade follows. The 192-Cα START-to-R4 comparison is Kabsch-superposed RMSD 0.4191 Å, or raw 0.4229 Å. HOH inventory changes from 0 to 146. These inventory/displacement measurements do not by themselves establish improved model quality.

Sources: CASE_NUM, CASE_FIX

### S07 — State what changed and what is missing.

1SAR: displacement, inventory, and fit are distinct evidence

Movement and added waters describe change; a quality claim needs more.

- 192 Cα: Kabsch RMSD 0.4191 Å; raw RMSD 0.4229 Å.
- HOH inventory: 0 → 146 in retained START → R4 coordinates.
- Historical PHENIX R-free: 0.3956 → 0.2116.
- R7 coordinates are absent from the retained archive.

Name the evidence type before interpreting direction: inventory and displacement derive from retained coordinates; R-free values are historical PHENIX reports with missing raw-output/effective-selection context. The historical fit reduction is descriptive and has no newly assigned independent quality verdict. The deposited entry does not supply a deposited R-free. The source correction withdraws the old claim that the log certified restored B:97:SO4 or 1,654 heavy atoms.

Sources: CASE_NUM, CASE_FIX

### S08 — Start with the population actually measured.

Enrolled extreme-resolution X-ray controls

Actual resolution and inherited enrollment labels answer different questions.

- Inspect the 22 enrolled control structures.
- Compare actual d_min with stored stratum labels.
- Each point is one enrolled structure.
- Compare the actual cutoff split with stored labels.
- d_min: High-resolution diffraction limit, in ångströms (Å).
- Enrolled set: The retained structures admitted to this control series.
- Stratum label: The inherited sampling label, not a recomputed cutoff.

The named recovery cases come from this actual enrolled 22-protein control set. Actual resolution and inherited labels are separate fields. The original scientific pin f3cfad3 and December label-layout derivative are preserved. This is narrow extreme-resolution control coverage, not a representative agent-benefit cohort.

Sources: F01, COHORT

### S09 — These controls occupy a narrow resolution range.

22 enrolled structures; actual d_min versus stored stratum

The observed range is 0.79–1.00 Å.


Figure: `fig01`. 2026-12-08 label-layout derivative. Actual d_min: 15 ≤0.90 Å / 7 >0.90 Å; stored stratum: 20 true / 2 false.

Figure 1 label-layout derivative dated 2026-12-08. The November builder is pinned at 638682d7; its scientific inputs remain at f3cfad3. Only the two Panel A stratum labels are wrapped onto separate stratum, T/F, and count lines. The original PNG and manifest stay unchanged; this derivative has its own output digest. Every scientific manifest field is checked against the historical record. The source manifest gives median d_min 0.895 Å and all 22 accession identities. Point positions express actual resolution. The stored Boolean stratum is inherited enrollment metadata. Do not describe the 20/2 label split as the actual resolution split.

Sources: F01, COHORT, F01BUILD

### S10 — Coverage belongs in every generalization.

Extreme-resolution controls and prospective tier coverage

The control set is useful within its observed domain.

- 22 controls span 0.79–1.00 Å.
- Actual resolution splits 15 / 7 at 0.90 Å.
- This set does not establish four-tier coverage.

Ask the room: if every point lies near atomic resolution, what claim can this support about a lower-resolution refinement? Wait briefly for responses. The answer is a scope limit, not a reason to discard the controls. The prospective profile-development coverage remains a separate requirement under issue 1047.

Sources: F01, PROFILE

### S11 — Measure what happens to a good starting model.

Round-9 null refinement and ΔR-free

A null control measures protocol-induced change against its declared baseline.

- Re-evaluate regenerated null changes through three paths.
- Keep the REFMAC ANIS convention explicit.
- Positive values mean a larger residual than baseline.
- Each point is one structure; compare full distributions.
- Null refinement: Refinement starting from an already refined reference.
- ΔR-free: Post minus deposited-baseline R-free; a fraction.
- ANIS: REFMAC convention applying anisotropic displacement parameters.

R-free is a fractional residual, not a percentage point unless explicitly converted. These distributions compare post-refinement values against the deposited baselines used by the historical control protocol. The tools' sample counts differ: PHENIX and Gemmi have 22, REFMAC ANIS has 21 because 9YGW is unevaluable on that path.

Sources: F02, R9

### S12 — Small median shifts still have a distribution.

Round-9 null ΔR-free; PHENIX, Gemmi, REFMAC ANIS

Read the tails and named exceptions alongside the center.


Figure: `fig02`. Median ΔR-free: +0.00330 / +0.00365 / +0.00370; n=22 / 22 / 21. REFMAC excludes 9YGW.

Reused Figure 2, pinned to the historical scientific sources. The three medians are PHENIX, Gemmi and REFMAC ANIS in that order. Each path retains its own model/data calculation conventions. The distribution is a control result in this domain; it does not supply an unconditional cross-tool offset band or prove the quality of a new target.

Sources: F02

### S13 — Keep unavailable cases in the accounting.

Round-9 sample sizes and instrument-specific null behavior

A missing tool result changes coverage, not the target list.

- PHENIX and Gemmi: 22 targets each.
- REFMAC ANIS: 21; 9YGW remains unavailable.
- Tool agreement does not replace a quality assessment.

The plot does not hide 9YGW by pretending every path has n=22. Coverage is metric- and context-specific. These control measurements motivate checking conventions; they are not independent evidence for every prospective score or a universal comparison threshold.

Sources: F02, GUIDE

### S14 — A model convention can reverse the apparent direction.

2VXN null control: REFMAC ISOT versus ANIS

Compare the same subjects under explicitly named displacement-parameter conventions.

- Pair the 21 evaluable REFMAC null-control subjects.
- Compare ISOT and ANIS ΔR-free.
- Follow each structure's line between conventions.
- Locate 2VXN crossing the zero-change line.
- ADP: Atomic displacement parameter describing positional spread.
- ISOT: Isotropic displacement-parameter convention.
- Paired line: The same structure observed under both conventions.

2VXN is a named example with an actual convention contrast. ISOT and ANIS must not be pooled as one REFMAC instrument. This retained control example differs from the unresolved causal decomposition of the later 1SAR START clashscore difference. A mechanism established in one experiment does not transfer to another observable.

Sources: F03, R9

### S15 — 2VXN changes sign when its ADP convention changes.

Paired Round-9 REFMAC null ΔR-free, n=21

2VXN moves from −0.0122 under ISOT to +0.0130 under ANIS.


Figure: `fig03`. The same 21 subjects are paired; 9YGW is absent. Sign agreement with PHENIX/Gemmi rises from 17/21 to 20/21.

Reused Figure 3. The figure's sign-agreement fractions concern the paired null-control comparison, not agent win rates. Keep the ordinate as fractional ΔR-free and the two REFMAC conventions separate.

Sources: F03

### S16 — The comparison must name the model convention.

2VXN null endpoints and the dated narrative correction

A score needs its comparison context.

- 2VXN PHENIX / Gemmi null ΔR-free: +0.0214 / +0.0220.
- REFMAC ISOT: −0.0122; ANIS: +0.0130.
- Use the corrected values and preserve the older record.

The dated correction distinguishes a transcription error from a real convention effect. The old assessment summary's +0.0053/+0.0067 strings were incorrect for this null row. The retained endpoints give PHENIX 0.1043→0.1257 and Gemmi 0.1059→0.1279. REFMAC ISOT is 0.1712→0.1590, whereas ANIS is 0.1371→0.1501. The convention change explains the historical sign disagreement; it does not explain the transcription error. This null convention contrast does not certify the separate 2VXN recovery leg, which retained a third-opinion stand-down.

Sources: CORR, R9, R11_HOLD

### S17 — Test recovery against the same reference.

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

### S18 — Read the remaining offset.

7R2H: perturbed → recovered, each versus deposition

PHENIX ΔR-free: +0.2872 → +0.0110.


Figure: `fig04`. ΔR-free: fraction; REFMAC ISOT. Raw all-shared-Cα RMSD: Å, no superposition; pair count not retained.

Registered recovery with residual fit offset. Recorded recovered verdict: not-degraded; recovery_success=true; F-data=true; fit_degraded=false. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S19 — A registered success can retain an offset.

7R2H: the recorded outcome and its scientific limits

7R2H satisfies the historical combined rule, with a visible residual.

- Historical recovery_success=true; recovered not-degraded.
- Residual ΔR-free remains positive in all three channels.
- F-data=true; combined C1 fit_degraded=false.
- This is a marginal registered success, not perfect restoration.

The classification is reproduced as historical registration evidence; no current criterion binding or new universal quality grade is added. Round 4 reports five registered successes but identifies two as missing-REFMAC fallback artifacts. Its three genuine but marginal examples include 7R2H. We select 7R2H because all three fit channels are present, and contrast it with 6Q01's partial recovery. Neither a small coordinate RMSD nor a favorable label alone establishes complete repair.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S20 — Test recovery against the same reference.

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

### S21 — Read the remaining offset.

6Q01: perturbed → recovered, each versus deposition

PHENIX ΔR-free: +0.2762 → +0.0341.


Figure: `fig05`. ΔR-free: fraction; REFMAC ISOT. Raw all-shared-Cα RMSD: Å, no superposition; pair count not retained.

Partial recovery with residual fit degradation. Recorded recovered verdict: FIT-DEGRADED; recovery_success=false; F-data=true; fit_degraded=true. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S22 — Partial recovery remains measurable.

6Q01: the recorded outcome and its scientific limits

6Q01 repairs much of the displacement but retains fit degradation.

- Historical recovery_success=false; recovered FIT-DEGRADED.
- Coordinates approach deposition; fit remains offset.
- PHENIX/Gemmi/REFMAC residuals: +0.0341/+0.0351/+0.0239.
- All three exceed their own historical C1 lines.

6Q01 retains recovery_success=false and recovered FIT-DEGRADED under the original Round-4 registration. All three recovered ΔR-free channels exceed their own historical C1 lines. The reduction in raw coordinate displacement is partial recovery, not a fit-restoration pass. This selected illustration does not estimate a cohort success rate or establish agent superiority. No current criterion binding or new universal quality grade is added.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S23 — Separate fit from coordinate recovery.

7R2H and 6Q01: the same Round-4 comparison design

Ask whether a small displacement is enough to establish recovery.

- Compare recovered states from the same control round.
- Keep fit and coordinate units in separate panels.
- Left: recovered ΔR-free in three tool channels.
- Right: raw all-shared-Cα RMSD; no pair count available.
- Residual: The offset remaining after recovery, relative to deposition.
- Combined C1 rule: Requires all three tool-specific fit offsets above their historical lines.

Pause for the audience: what additional measurement would you need before calling a small coordinate shift a repair? Keep these two named examples within their 22-control parent cohort. Selection illustrates a scientific distinction and does not estimate a success rate. Do not treat the 1SAR Kabsch fit or the later Round-10 solvent protocol as extra points in this comparison.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S24 — Similar coordinate recovery can differ in fit.

Recovered 7R2H versus recovered 6Q01; Round 4 only

7R2H: historical registered success with residual offset. 6Q01: partial recovery.


Figure: `fig06`. Both panels use state versus deposition. Cα RMSD is raw, all shared atoms; its denominator is unavailable.

The paired panel contains only the recovered states already shown. Fit units are fractions; coordinate units are Å. REFMAC is the historical BREF ISOT convention. No line connects fit to RMSD as if they shared a scale. All shared Cα values are 0.0156 Å for 7R2H and 0.0462 Å for 6Q01. The subset n=114/98 is deliberately not reused. A historical success is not a claim that every diagnostic flag cleared; 7R2H F-data remains true.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S25 — Keep the cases and the cohort together.

Two named examples within 22 completed Round-4 controls

A score needs its comparison context.

- 7R2H: registered success, residual fit offset.
- 6Q01: partial recovery, historical FIT-DEGRADED.
- Both are native controls, not agent-superiority evidence.
- Missing-REFMAC fallback cases are not success exemplars.

The full Round-4 record has 22 completed cases. Five meet the registered success label, but the narrative identifies 9YGW and 8R5K as fallback artifacts and calls 7R2H/6ZWY/9TXE genuine but marginal. This deck does not turn the selected 1-of-2 contrast into a cohort success rate. The actual 22-control population, null distributions, and 2VXN convention contrast retain their own earlier figure sequences.

Sources: ROUND4, R4_READOUT, SHIFT_METHOD, C1_METHOD, R4_CONV

### S26 — Return to the exact subject.

1SAR: START diagnostics and R4 output disclosure

The next two figures concern different stages and different populations.

- START: native atom-population diagnostic.
- R4: written PDB/mmCIF atom census.
- R5/R6: retained coordinates, no new diagnostic here.
- R7: log claims without retained coordinates.
- T05: The geometry-validation task in this harness.

After the recovery controls, return to 1SAR. The START diagnostic concerns scoring populations; the R4 disclosure concerns written output formats. Neither repairs the missing raw provenance of historical fit rows, supplies an R4/R5/R6 diagnostic trajectory, or recovers R7 coordinates. This separation is the same subject-first discipline used in the named recovery figures.

Sources: CASE, OLD1SAR, TOOLS

### S27 — Inspect the atoms that actually enter the score.

New START-only native T05 population diagnostic

Prepared atoms, selected atoms, and the score denominator can differ.

- Capture standalone and PHENIX CLI-equivalent START calls.
- Retain native populations, counts, flags, and raw outputs.
- Compare selected counts separately from denominators.
- Read 93 / 94 serious label pairs with the count rules.
- Prepared population: Atoms after the pipeline's hydrogen preparation.
- Selected population: Prepared source/target keys admitted by native masks.
- Clashscore: Serious label-pair count per 1,000 denominator atoms.

This is new actual START evidence from PR 1923, not a START→R4→R5→R6 series. Both prepared models contain 2,884 atoms and 1,386 H/D keys. The observer is a separately built repository-owned instrumented Probe source snapshot, checked for stock/observer output equality for the same inputs and flags. It does not attest installed-binary internals or create an independent scientific oracle.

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
- Both records retain independent_oracle=false.
- No R4/R5/R6 trajectory or scientific admission follows.

The distinct executables share Probe source lineage. Equal H/D keys do not imply equal H coordinates. causal_decomposition_established and scientific_comparison_admitted remain false. The owned three-oxygen control checks generated-node retention and ambiguous label grouping; it is an implementation control, not another protein result. Failed START Attempts 01–03 remain failed and preserved.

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

### S33 — The 1SAR evidence has several distinct layers.

Historical summaries, current diagnostics, and unavailable observations

A new diagnostic does not supply missing provenance for an old measurement.

- Historical summaries: retained values with raw-output limits.
- Current START: native population and replay evidence.
- R4 REFMAC: diagnostic output disclosure; admission held.
- R7: log claims without retained coordinates.

The fifth part turns these distinctions into reusable reporting. Keep observation dates and correction dates separate. The historical summary metrics remain usable within their documented limits, but the new START capture does not retroactively recover their effective selections or raw outputs. A complete independently checked trajectory is a further scientific deliverable.

Sources: CASE, POP, HOUT

### S34 — Synthetic examples exercise the study machinery.

Stage 3/4 contracts, custody, failure accounting, statistics, and plots

Synthetic fixtures demonstrate reporting behavior; real-study readiness remains separate.

- Synthetic targets and schedules exercise the contracts.
- Seven plot families retain their input and output lineage.
- Real freeze, enrollment, execution, and outcomes remain absent.
- Synthetic fixture: Constructed implementation example, not an enrolled protein result.
- Result-free freeze: A prospectively bound study configuration before outcomes.

This slide labels Stage 3/4 as synthetic. The retained Stage 4 fixture has 48 constructed targets and schedules, but those counts are implementation accounting rather than enrolled experimental subjects. Technical freezes remain false, provider selection null, actual outcomes empty. Green software checks establish contract behavior, not refinement benefit or agent superiority. The real qualification path is still governed by 1047/1048.

Sources: STAGE4

### S35 — Retained examples support offline first use.

Fixed assessment report, START/control replay, and current EVAL→QDS contract

Reuse starts with explicit inputs, output meaning, and failure behavior.

- Regenerate the fixed retained assessment report.
- Replay START and its owned control without native tools.
- Represent observations with subject-bound EVAL and QDS records.
- EVAL: Structured source evaluation and measurement record.
- QDS: QualityDataSheet derived from pinned source evaluations.

At the pinned source revision, assess_refinement.py is a fixed retained-example report, not an arbitrary-input scorer. The existing diagnostic replay consumes the full phantom_control01 bundle, including its START parent. Dependency installation is separate from offline replay. The current EVAL→QDS machinery requires explicit subjects and source pins; assessment JSON is not automatically a canonical EvaluationRun. The approved resource work will document and bound these interfaces.

Sources: ASSESS, POP, QDS

### S36 — The approved roadmap supports reuse.

Presentation → first-use resource → retained-job reporting interface

Deliver the reporting path while preparing the separate scientific qualification packet.

- Current source package and local slide export
- Offline first use, current records, bounded own-input support
- Retained-PHENIX-job reports and a read-only agent interface
- Parallel result-free qualification under 1047/1048

This is the active owner-approved engineering roadmap recorded on 2026-12-08, not a claim that these deliveries were already on scientific source commit 638682d7. The presentation and first-use branches proceed first; the job/report adapter follows the frozen resource API. A separate result-free qualification packet distinguishes implementable bindings, live choices and prerequisites. Per-PR review, green reviewed-head Linux/macOS CI, and explicit merge approval still apply. No native campaign, paid provider call, held-out enrollment, external publication, or scientific hold release is implied. See this package's questions.md and the current NEXT_TASKS.md.

Sources: 

### S37 — Stronger claims need specific new evidence.

Complete trajectories and prospective agent-versus-baseline comparisons

Name the missing evidence before expanding the claim.

- Trajectory: matched retained endpoints and independent measurements.
- Causality: a design that separates the competing factors.
- Benefit study: qualified inputs, real freeze, and paired outcomes.
- REFMAC admission: the held producer and population witnesses.

These are claim-specific prerequisites. Optional causal decomposition need not block the methods presentation or offline reporting. The current REFMAC F3/Attempt-05 hold remains. A complete 1SAR trajectory can explicitly target START/R4/R5/R6; inclusion of R7 additionally needs the absent coordinates. The prospective comparison requires its real input and configuration qualification, and no superiority outcome is available from synthetic Stage 3/4 fixtures.

Sources: GUIDE, STAGE4, REFMAC

### S38 — Contributions.

Named cases, visible comparison context, and reusable reporting

A score needs its comparison context.

- 1SAR connects reported results to retained model stages.
- 7R2H and 6Q01 separate coordinate recovery from fit.
- 2VXN exposes an ADP-convention effect.
- START and R4 diagnostics keep their population limits.

Keep this Contributions slide visible during questions. Repeat the promise and recurring phrase: a score needs its comparison context. The case-series package organizes retained evidence; it adds no experiment or new scientific grade. Historical recovery labels, incomplete 1SAR fit provenance, one-subject START diagnostics and unproven internal R4 scatterer population remain explicit. Suggested final words: The case reports show what was compared and which evidence is still missing.

Sources: GUIDE, POP, HOUT, ROUND4, R4_READOUT

