# Assessing protein refinement

Date: 2026-12-08. Evidence base: `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`.

This sidecar retains presenter notes and full source identities. PDF pages contain short source IDs.
Measured bounds are a clipping check. Every exported slide still requires visual review at presentation size.

## S01 — Assessing protein refinement.

Retained 1SAR evidence, control distributions, and reusable reporting

You will be able to tell which refinement claims the retained evidence supports, and what each stronger claim needs.

Opening promise: by the end, listeners can distinguish implementation agreement, support for a model's intended use, and improvement over its actual input. This is a methods and retained-evidence review. The scientific examples concern 1SAR; the owner's separate 1NAR identifier question remains recorded in questions.md. The 30–40 minute duration and research audience are editorial defaults under the approved roadmap. Do not open with a joke. Keep room lights up and use the figures' labels rather than a laser pointer.

Sources:

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S02 — Ask three separate questions.

Measurement agreement · model suitability · change from the actual input

Agreement, suitability, and improvement need different evidence.

First part: decide what question is being answered. Agreement on the same observable does not establish accuracy or benefit. A suitable final model may still have improved little; a large movement may be damaging. The relevant before/after baseline is the model supplied to refinement. A deposited structure is a reference and is the baseline only when it actually served as the input.

Sources:

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S03 — Keep the evidence attached to the number.

Subject identity, selections, provenance, and independent coverage

A score needs its comparison context.

The repository binds observations to exact subjects and retains limitations in the report. Shared code or reference data can limit independence even when executable names differ. A cctbx-only observation needs its explicit coverage qualification; it cannot grade PHENIX by itself. The deposited entry or publication provides a tiebreaker only for the corresponding reference claim.

Sources:

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- RULES: `CODING_STANDARDS.md` · Trust model; rules 13b–13i · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `792ebd9180e6b21b9914c5cb135930a7e9f738744776e3760416b2c3e2fb6636`

## S04 — Different checks see different features.

Experimental fit, stereochemistry, displacement, and local sites

Choose a measurement for the question and retain its assumptions.

Keep the decided Q3 taxonomy: A/B/C later in the talk are three benchmarked bond-geometry configurations, not all geometry validation. Contact analysis, backbone/side-chain classification, and restraint deviations answer different questions. Reduce and Probe do not themselves produce Ramachandran or rotamer classifications. ProSMART provides structural comparison/external restraints; it is not the Ramachandran Z-score producer. No current installation inventory is implied by this taxonomy.

Sources:

- TOOLS: `ref/tools_and_measurements_guide.md` · sections 1–9 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `66c379ac73fb20dc9d2b73a0b1aff1b4010643db017370414cbefc8153e45227`
- GEOM: `ref/research/tolerance_benchmark_restraint_library.md` · A/B/C comparison; current interpretation and matched-library limitation · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `86dcd91b42298c64cb003cfd99e1805252f2c75fd3885cbdc6dd33f47726f8ab`

## S05 — A rule and its evidence have separate histories.

Historical threshold ledger and registered null-fit bands

Read policy state and evidence state as separate descriptions.

Second part: distributions make heterogeneity visible. Begin with a documentary figure so the audience does not mistake a threshold register for empirical samples. Figure 7 is reused unchanged from November, with scientific input pin f3cfad326f28ddbf652dcdb0c5858443bee6e413. Counts of components and rows are different units. A retained record does not guarantee independent calibration or complete execution provenance.

Sources:

- F07: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig07_threshold_evidence_history] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- LEDGER: `ref/threshold_evidence_status.yaml` · sections 3 and 4 component evidence/policy states · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `adc91d21fc554d97f57412698899a3bdcf8d613b7358fa13206ccc81e9b97cb8`

## S06 — The ledger preserves different kinds of support.

Historical §3/§4 inventory and §6 FIT threshold registrations

The three panels summarize evidence, policy, and FIT-registration history.

Reused Figure 7. Panel A shows evidence state, B policy state, and C FIT-registration history. The historical figure's 23/41 retained_record and 29/41 active_conditional counts classify the same 41 components along different axes; they are not additive. Its FIT history shows retired Round-4, historical Round-7 ISOT and Round-9 ANIS registrations. These are scoped historical registrations, not newly admitted universal pass/fail criteria. The figure manifest carries the source files, source digests, historical thresholds, and units.

Sources:

- F07: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig07_threshold_evidence_history] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S07 — Preserving a result does not validate every use.

Retained evidence, conditional policy, and calibration limits

A report must retain both the observation and its applicable scope.

The current descriptive ledger still distinguishes T15's unproven historical denominator and the suspended flip-grading policy. Reproducibility, independent corroboration, and permission to grade are separate. The count here describes the existing scoped inventory; it is not a count of validated benchmarks or a readiness percentage.

Sources:

- F07: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig07_threshold_evidence_history] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- STATUS: `ref/threshold_evidence_status.yaml` · secondary_structure and h_placement rows · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `28cfeef2a94f016ab4c18a0b92637f6d4c0e6ba82a1d67c8da8fa08d75007ccb`

## S08 — Start with the population actually measured.

Enrolled extreme-resolution X-ray controls

Actual resolution and inherited enrollment labels answer different questions.

The negative-control series uses a narrow extreme-resolution population. Its enrollment metadata and actual resolutions must remain distinguishable. The later dated source correction explains why replacement structures can inherit a stratum label that differs from the actual 0.90 Å cutoff. This example does not establish development coverage across all prospective resolution tiers.

Sources:

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`

## S09 — These controls occupy a narrow resolution range.

22 enrolled structures; actual d_min versus stored stratum

The observed range is 0.79–1.00 Å.

Figure 1 label-layout derivative dated 2026-12-08. The November builder is pinned at 638682d7; its scientific inputs remain at f3cfad3. Only the two Panel A stratum labels are wrapped onto separate stratum, T/F, and count lines. The original PNG and manifest stay unchanged; this derivative has its own output digest. Every scientific manifest field is checked against the historical record. The source manifest gives median d_min 0.895 Å and all 22 accession identities. Point positions express actual resolution. The stored Boolean stratum is inherited enrollment metadata. Do not describe the 20/2 label split as the actual resolution split.

Sources:

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`
- F01BUILD: `data/coscientists/openscientist/slides_2026-11-06/build_figures.py` · build_fig01_cohort_resolution · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b2b230956a960e66d4f2302f5b7755c9c745ff2bc8b09ef525ad999bf3444a2e`

## S10 — Coverage belongs in every generalization.

Extreme-resolution controls and prospective tier coverage

The control set is useful within its observed domain.

Ask the room: if every point lies near atomic resolution, what claim can this support about a lower-resolution refinement? Wait briefly for responses. The answer is a scope limit, not a reason to discard the controls. The prospective profile-development coverage remains a separate requirement under issue 1047.

Sources:

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- PROFILE: `ref/research/phenix_stage2_profiles_guards_2026-11-16.md` · development coverage and qualification boundaries · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `a75735f04f4a3964f6433539d7392be2ec3204de683788bf5b6bc07a0bc0f173`

## S11 — Measure what happens to a good starting model.

Round-9 null refinement and ΔR-free

A null control measures protocol-induced change against its declared baseline.

R-free is a fractional residual, not a percentage point unless explicitly converted. These distributions compare post-refinement values against the deposited baselines used by the historical control protocol. The tools' sample counts differ: PHENIX and Gemmi have 22, REFMAC ANIS has 21 because 9YGW is unevaluable on that path.

Sources:

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S12 — Small median shifts still have a distribution.

Round-9 null ΔR-free; PHENIX, Gemmi, REFMAC ANIS

Read the tails and named exceptions alongside the center.

Reused Figure 2, pinned to the historical scientific sources. The three medians are PHENIX, Gemmi and REFMAC ANIS in that order. Each path retains its own model/data calculation conventions. The distribution is a control result in this domain; it does not supply an unconditional cross-tool offset band or prove the quality of a new target.

Sources:

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S13 — Keep unavailable cases in the accounting.

Round-9 sample sizes and instrument-specific null behavior

A missing tool result changes coverage, not the target list.

The plot does not hide 9YGW by pretending every path has n=22. Coverage is metric- and context-specific. These control measurements motivate checking conventions; they are not independent evidence for every prospective score or a universal comparison threshold.

Sources:

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S14 — A model convention can reverse the apparent direction.

2VXN null control: REFMAC ISOT versus ANIS

Compare the same subjects under explicitly named displacement-parameter conventions.

2VXN is a named example with an actual convention contrast. ISOT and ANIS must not be pooled as one REFMAC instrument. This retained control example differs from the unresolved causal decomposition of the later 1SAR START clashscore difference. A mechanism established in one experiment does not transfer to another observable.

Sources:

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S15 — 2VXN changes sign when its ADP convention changes.

Paired Round-9 REFMAC null ΔR-free, n=21

2VXN moves from −0.0122 under ISOT to +0.0130 under ANIS.

Reused Figure 3. The figure's sign-agreement fractions concern the paired null-control comparison, not agent win rates. Keep the ordinate as fractional ΔR-free and the two REFMAC conventions separate.

Sources:

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S16 — The comparison must name the model convention.

2VXN null endpoints and the dated narrative correction

A score needs its comparison context.

The dated correction distinguishes a transcription error from a real convention effect. The old assessment summary's +0.0053/+0.0067 strings were incorrect for this null row. The retained endpoints give PHENIX 0.1043→0.1257 and Gemmi 0.1059→0.1279. REFMAC ISOT is 0.1712→0.1590, whereas ANIS is 0.1371→0.1501. The convention change explains the historical sign disagreement; it does not explain the transcription error.

Sources:

- CORR: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.2: 2VXN unchanged_null narrative · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S17 — Recovery needs its own reference comparison.

Round-10 ordered-solvent recovery: osol_h

Recovery deltas here are relative to the deposited baseline.

Round 10 changed multiple protocol factors. This comparison therefore does not isolate a hydrogen effect. The retained JSON contains deltas, not matching absolute pre/post R-work and R-free endpoints. A plot can honestly show those deltas without inventing missing endpoint values.

Sources:

- F04: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig04_r10_recovery_delta_rfree] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R10: `ref/research/data/negative_control_round10_recover.json` · osol_h per-target recovery rows · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `1c6e710e87bb08c23d77b1fa3a7aea2fe18a136b00cec6d35d40e2d171b78bb7`

## S18 — Recovery leaves different residuals across targets.

Round-10 osol_h ΔR-free, n=22 / 22 / 21

2VXN remains a named disagreement rather than a pooled success.

Reused Figure 4. All triples are PHENIX, Gemmi, then REFMAC ANIS. REFMAC has 21 targets, with 9YGW unavailable. These are recovery versus deposition deltas; they are not new agent-refinement trajectories. Round-11 follow-up later retained a candidate-leg stand-down for 2VXN rather than forcing a third-opinion verdict.

Sources:

- F04: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig04_r10_recovery_delta_rfree] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S19 — An unresolved discrepancy remains useful evidence.

Recovery conventions and the 2VXN candidate-leg stand-down

Preserve the discrepancy and its disposition.

The null-control ADP lesson and the recovery-leg disagreement are separate findings. The Round-11 registered safety sweep rejected the proposed post-agreement amendment and retained the explicit 2VXN candidate-leg third-opinion stand-down. The talk uses this as an example of preserving a boundary after falsification, not as evidence that all REFMAC measurements are invalid.

Sources:

- R10: `ref/research/data/negative_control_round10_recover.json` · osol_h per-target recovery rows · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `1c6e710e87bb08c23d77b1fa3a7aea2fe18a136b00cec6d35d40e2d171b78bb7`
- R11: `ref/research/negative_control_round11.md` · Z3 and candidate-leg third-opinion stand-down · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `3810583fa293fe4066fe0ed1a4b07025e21ac6eed974ed8fe087b0e1c6e4f54e`

## S20 — The reference library changes a geometry score.

Bond-length RMSD across three A/B/C configurations

A geometry deviation is defined relative to particular targets and restraints.

Third part: geometry measurements. A/B/C are the three configurations actually benchmarked in the retained 17-model table. Broader contact, conformation, and energy models remain a taxonomy rather than extra arms in that comparison. The figure keeps its historical f3cfad3 scientific inputs and published table precision, without a new raw rerun. GEOM cites the current 638682d7 interpretation and matched-library limitation separately. RMSD here is in Å, not RMSZ.

Sources:

- F05: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig05_bond_rmsd_abc] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- GEOM: `ref/research/tolerance_benchmark_restraint_library.md` · A/B/C comparison; current interpretation and matched-library limitation · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `86dcd91b42298c64cb003cfd99e1805252f2c75fd3885cbdc6dd33f47726f8ab`

## S21 — Library and population both affect the comparison.

17-model bond RMSD; 6 equal-count and 11 unequal-count cases

A–B changes the library; B–C also changes the implementation and potentially the restraint population.

Reused Figure 5. A is PHENIX CDL, B is PHENIX E&H, and C is Gemmi 0.7.4 with the retained configuration. Six models have equal restraint counts and eleven have unequal counts. Equal counts do not prove identical restraint identities; the unequal-count lists were not diffed in the retained record. No single universal agreement threshold is drawn across these contrasts.

Sources:

- F05: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig05_bond_rmsd_abc] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S22 — A shared unit does not make two scores interchangeable.

Bond-library, engine, and restraint-population boundaries

Match definitions before interpreting an offset as an implementation floor.

The retained comparison supports sensitivity to library and population choices. It does not directly measure a matched-library cross-engine floor. GEOM is pinned to current 638682d7 for that corrected interpretation; F05 retains the unchanged figure and historical f3cfad3 scientific inputs. The registry's conditional policy band is a separate policy statement; the figure cannot establish its calibration by treating B–C as a matched-library experiment.

Sources:

- F05: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig05_bond_rmsd_abc] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- GEOM: `ref/research/tolerance_benchmark_restraint_library.md` · A/B/C comparison; current interpretation and matched-library limitation · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `86dcd91b42298c64cb003cfd99e1805252f2c75fd3885cbdc6dd33f47726f8ab`

## S23 — Compare classifications on the same residues.

Round-46 rotamer percentages and shared-key OUTLIER agreement

Different denominators can change aggregate percentages while shared labels agree.

This is a separate geometry cohort, not the 22 control structures. The plotted population contains 41 models after 12CI's zero shared rotamer denominator is excluded. Allowed is not OUTLIER. PHENIX and wwPDB share MolProbity lineage, so shared-label agreement is not independent classifier validation.

Sources:

- F06: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig06_round46_rotamer_outlier_pct] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- ROTA: `ref/research/t05_classification_floor_adoption_2026-09-27.md` · producer lineage and summarized-output limitations · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `27f42ce4f4238782559c5c260abaeba6aaadc4d656033a88e44509cb2a984b94`

## S24 — Aggregate offsets can coexist with shared-label agreement.

41-model Round-46 comparison; 12CI excluded for zero shared denominator

The shared-key binary verdict agreement is 38,744 / 38,744.

Reused Figure 6. The complete retained table contains 42 rows, with 41 positive shared rotamer denominators. The shared-key agreement is reconstructed from summarized producer outputs, not a fresh XML/log audit. The percentage-point offsets use the historical figure's signed comparison. This should not be described as two independent methods agreeing perfectly.

Sources:

- F06: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig06_round46_rotamer_outlier_pct] · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S25 — Both the denominator and the producer matter.

Shared-residue agreement and shared implementation lineage

A score needs its comparison context.

This closes the distribution section: cohort, convention, restraint population, residue denominator, and producer lineage each change the interpretation. The next example follows those same questions into the actual 1SAR retained artifacts.

Sources:

- ROTA: `ref/research/t05_classification_floor_adoption_2026-09-27.md` · producer lineage and summarized-output limitations · commit `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `27f42ce4f4238782559c5c260abaeba6aaadc4d656033a88e44509cb2a984b94`
- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S26 — The packaged final model is round four.

1SAR ribonuclease Sa: START, R4, R5, R6, and log-only R7

Keep every round's actual subject identity visible.

Fourth part: the retained 1SAR example. START is archive member data/1sar.pdb; packaged R4 is data/1sar_final.pdb; R5 and R6 are data/1sar_round5.pdb and data/1sar_round6.pdb. Do not join R7's logged scores to a measured trajectory. The bounded absence claim concerns the retained archive, not every upstream store. The separate user-requested identifier 1NAR remains unresolved and is not silently substituted or relabeled. This deck explicitly presents the available 1SAR case.

Sources:

- CASE: `ref/research/refinement_assessment_case_study_2026-10-18.md` · section 2.1 provenance inventory; sections 2.2–2.4 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `8d87b64eec4c7bf17f03424e754ea20a275aff036e499850466bfdfd96250cef`
- OLD1SAR: `data/coscientists/openscientist/slides_2026-11-06/slides.md` · S19–S20: archive and deposition identities · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `faf942f898483cf45aa7760dae909787d51d1508497057843453fc917293a86d`

## S27 — Inspect the atoms that actually enter the score.

New START-only native T05 population diagnostic

Prepared atoms, selected atoms, and the score denominator can differ.

This is new actual START evidence from PR 1923, not a START→R4→R5→R6 series. Both prepared models contain 2,884 atoms and 1,386 H/D keys. The observer is a separately built repository-owned instrumented Probe source snapshot, checked for stock/observer output equality for the same inputs and flags. It does not attest installed-binary internals or create an independent scientific oracle.

Sources:

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`

## S28 — Equal denominators can hide different selections.

1SAR START: standalone Reduce/Probe versus PHENIX CLI-equivalent

Selected atoms: 2,882 / 2,884. Score denominators: 2,884 / 2,884. Serious label pairs: 93 / 94.

The pair order is standalone then PHENIX. Standalone native count 2,882 is a supplemental membership check; the legacy occupancy-unfiltered scoring denominator remains 2,884. PHENIX native count 2,884 is its score denominator. Source and target selections each have these counts. The excluded standalone keys are CYS B72 SG and its preparation-added HG, both occupancy 0.30; the retained masks are ogt33 and ogt1. They are prepared-input nodes, not generated phantom nodes. These facts establish a selection difference, not the cause of the full score difference.

Sources:

- POPRAW: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/populations.json` · /standalone and /phenix: populations, denominator_count, clash_pair_count, clashscore · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `aecce2e6853c52228c67aa217f55381ecf6c4e0112bb4a14defd1a35f22755b2`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S29 — This diagnostic exposes the comparison's limits.

START population identity, shared Probe lineage, and causal boundaries

The population evidence is replayable; the score difference is not causally decomposed.

The distinct executables share Probe source lineage. Equal H/D keys do not imply equal H coordinates. causal_decomposition_established and scientific_comparison_admitted remain false. The owned three-oxygen control checks generated-node retention and ambiguous label grouping; it is an implementation control, not another protein result. Failed START Attempts 01–03 remain failed and preserved.

Sources:

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S30 — A written model is one view of the calculation.

R4 hydrogen disclosure: MAKE HYDR All / HOUT No

A hydrogen-free PDB does not establish a hydrogen-free structure-factor calculation.

The selected policy is Keep defaults, disclose. Under MAKE HYDR All / HOUT No, riding hydrogens contribute to structure factors while the written PDB is H-free. HOUT No is an output policy, not proof of an H-free internal calculation. Attempt 03 used installed CCP4 REFMAC5 5.8.0431; Attempt 04 used the separately identified instrumented producer. Neither diagnostic is scientifically admitted.

Sources:

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S31 — The two output formats contain different atom populations.

1SAR R4 Attempt-03 and Attempt-04 file censuses

Each PDB: 1,641 heavy atoms, 0 H/D. Each mmCIF: 1,641 heavy atoms plus 1,394 H.

The disclosure census is identical in count across the two retained attempts, but the producer identities remain different. Each mmCIF contains 1,394 H rows: 1,326 occupancy tokens are 1.000 and 68 are 0.000. Those tokens alone do not establish the internal active-scatterer census. Both scientific_admission fields are false and internal_active_scatterer_population_proven is false. This figure is arithmetic on the retained disclosure evidence, not a new native run.

Sources:

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`

## S32 — Output disclosure leaves an open question.

Written hydrogen counts and held REFMAC admission

Keep file population, internal calculation, and scientific admission separate.

The December disclosure obligation has shipped in repository source. That delivery is narrower than independent REFMAC admission or a complete refinement trajectory. The new START T05 diagnostic concerns a different subject and measurement; it cannot close the held R4 REFMAC gates.

Sources:

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S33 — The 1SAR evidence has several distinct layers.

Historical summaries, current diagnostics, and unavailable observations

A new diagnostic does not supply missing provenance for an old measurement.

The fifth part turns these distinctions into reusable reporting. Keep observation dates and correction dates separate. The historical summary metrics remain usable within their documented limits, but the new START capture does not retroactively recover their effective selections or raw outputs. A complete independently checked trajectory is a further scientific deliverable.

Sources:

- CASE: `ref/research/refinement_assessment_case_study_2026-10-18.md` · section 2.1 provenance inventory; sections 2.2–2.4 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `8d87b64eec4c7bf17f03424e754ea20a275aff036e499850466bfdfd96250cef`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`

## S34 — Synthetic examples exercise the study machinery.

Stage 3/4 contracts, custody, failure accounting, statistics, and plots

Synthetic fixtures demonstrate reporting behavior; real-study readiness remains separate.

This slide labels Stage 3/4 as synthetic. The retained Stage 4 fixture has 48 constructed targets and schedules, but those counts are implementation accounting rather than enrolled experimental subjects. Technical freezes remain false, provider selection null, actual outcomes empty. Green software checks establish contract behavior, not refinement benefit or agent superiority. The real qualification path is still governed by 1047/1048.

Sources:

- STAGE4: `ref/research/phenix_stage4_contracts_readiness_2026-11-28.md` · Status and scope; Figure families and retained lineage; Freeze refusal and execution boundary · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `304e9cdfe214abb1ba7dcb4d31444fa7e278cbd363763e78ac59f946d7ca78d0`

## S35 — Retained examples support offline first use.

Fixed assessment report, START/control replay, and current EVAL→QDS contract

Reuse starts with explicit inputs, output meaning, and failure behavior.

At the pinned source revision, assess_refinement.py is a fixed retained-example report, not an arbitrary-input scorer. The existing diagnostic replay consumes the full phantom_control01 bundle, including its START parent. Dependency installation is separate from offline replay. The current EVAL→QDS machinery requires explicit subjects and source pins; assessment JSON is not automatically a canonical EvaluationRun. The approved resource work will document and bound these interfaces.

Sources:

- ASSESS: `scripts/assess_refinement.py` · main: --output-json retained assessment interface · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `ecfc6f16f9e5b1c845427934036e8f0efd8274c15d8145467444cbca9fb0628d`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- QDS: `ref/quality_reporting.md` · section 5: current QDS implementation · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S36 — The approved roadmap supports reuse.

Presentation → first-use resource → retained-job reporting interface

Deliver the reporting path while preparing the separate scientific qualification packet.

This is the active owner-approved engineering roadmap recorded on 2026-12-08, not a claim that these deliveries were already on scientific source commit 638682d7. The presentation and first-use branches proceed first; the job/report adapter follows the frozen resource API. A separate result-free qualification packet distinguishes implementable bindings, live choices and prerequisites. Per-PR review, green reviewed-head Linux/macOS CI, and explicit merge approval still apply. No native campaign, paid provider call, held-out enrollment, external publication, or scientific hold release is implied. See this package's questions.md and the current NEXT_TASKS.md.

Sources:


## S37 — Stronger claims need specific new evidence.

Complete trajectories and prospective agent-versus-baseline comparisons

Name the missing evidence before expanding the claim.

These are claim-specific prerequisites. Optional causal decomposition need not block the methods presentation or offline reporting. The current REFMAC F3/Attempt-05 hold remains. A complete 1SAR trajectory can explicitly target START/R4/R5/R6; inclusion of R7 additionally needs the absent coordinates. The prospective comparison requires its real input and configuration qualification, and no superiority outcome is available from synthetic Stage 3/4 fixtures.

Sources:

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- STAGE4: `ref/research/phenix_stage4_contracts_readiness_2026-11-28.md` · Status and scope; Figure families and retained lineage; Freeze refusal and execution boundary · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `304e9cdfe214abb1ba7dcb4d31444fa7e278cbd363763e78ac59f946d7ca78d0`
- REFMAC: `ref/research/1sar_rerun_2026_11_09_contract_assessment.md` · admission gates and section 6.3 witness requirements · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `bec85a39d339aa28564e9f5825b2fabe8df5c4489eac94b84dfe46e2b0bbf681`

## S38 — Contributions.

A traceable assessment, explanatory examples, and a bounded route to reuse

A score needs its comparison context.

Leave this Contributions slide visible during discussion. Return to the opening promise: the audience can now distinguish what a retained score establishes and identify the evidence needed for a stronger claim. The source package and local export are presentation deliverables; neither promotes scientific readiness. Suggested final words: This community can make automated refinement easier to trust by making every comparison inspectable.

Sources:

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · commit `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
