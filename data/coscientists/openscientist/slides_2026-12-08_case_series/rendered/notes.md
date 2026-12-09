# Assessing protein refinement through named cases

Case source revision: `f712398303dd4de02c00382bb55789d6c57a9361`. Inherited sources keep their own revisions.

## S01 — Assessing protein refinement.

Opening promise: listeners will learn to separate coordinate change, experimental fit and historical recovery labels using named cases. This dated derivative preserves the original 38-slide package. The main comparison is 7R2H registered recovery with residual offset versus 6Q01 partial recovery; 1SAR teaches subject identity. The separate 1NAR question remains outside this retained evidence. Audience and 30–40 minute duration remain editorial defaults. Keep the room lights up; use figure labels rather than a laser pointer.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S02 — Ask three separate questions.

First part: decide what question is being answered. Agreement on the same observable does not establish accuracy or benefit. A suitable final model may still have improved little; a large movement may be damaging. The relevant before/after baseline is the model supplied to refinement. A deposited structure is a reference and is the baseline only when it actually served as the input.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S03 — Keep the evidence attached to the number.

The repository binds observations to exact subjects and retains limitations in the report. Shared code or reference data can limit independence even when executable names differ. A cctbx-only observation needs its explicit coverage qualification; it cannot grade PHENIX by itself. The deposited entry or publication provides a tiebreaker only for the corresponding reference claim.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- RULES: `CODING_STANDARDS.md` · Trust model; rules 13b–13i · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `792ebd9180e6b21b9914c5cb135930a7e9f738744776e3760416b2c3e2fb6636`

## S04 — Different checks see different features.

The case series uses fit and displacement together while retaining the broader measurement taxonomy. Contact analysis, conformation classification and restraint deviations answer different questions. Reduce/Probe do not themselves supply Ramachandran or rotamer classifications. Historical A/B/C bond-library and rotamer cohort figures remain intact in the original package; they are not additional arms of this named-case contrast.

- TOOLS: `ref/tools_and_measurements_guide.md` · sections 1–9 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `66c379ac73fb20dc9d2b73a0b1aff1b4010643db017370414cbefc8153e45227`
- GEOM: `ref/research/tolerance_benchmark_restraint_library.md` · A/B/C comparison; current interpretation and matched-library limitation · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `86dcd91b42298c64cb003cfd99e1805252f2c75fd3885cbdc6dd33f47726f8ab`

## S05 — Follow the actual model.

First named case: 1SAR ribonuclease Sa. The archived data are at 2.50 Å; the deposited reference is 1.80 Å. The actual START is the comparison baseline. Historical PHENIX fit rows lack complete raw-output/effective-selection evidence and do not constitute an independent trajectory. The next figure reads only numerical carriers of the frozen assessment, following the dated correction for R7 attribution.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S06 — The retained stages define the claim.

The figure shows START/R4/R5/R6 only as retained coordinate stages. R7 is an unavailable-coordinate box, with no plotted R-free value. Historical PHENIX values are 0.3956, 0.2116, 0.2104 and 0.2068; no independent before/after fit grade follows. The 192-Cα START-to-R4 comparison is Kabsch-superposed RMSD 0.4191 Å, or raw 0.4229 Å. HOH inventory changes from 0 to 146. These inventory/displacement measurements do not by themselves establish improved model quality.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S07 — State what changed and what is missing.

Name the evidence type before interpreting direction: inventory and displacement derive from retained coordinates; R-free values are historical PHENIX reports with missing raw-output/effective-selection context. The historical fit reduction is descriptive and has no newly assigned independent quality verdict. The deposited entry does not supply a deposited R-free. The source correction withdraws the old claim that the log certified restored B:97:SO4 or 1,654 heavy atoms.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S08 — Start with the population actually measured.

The named recovery cases come from this actual enrolled 22-protein control set. Actual resolution and inherited labels are separate fields. The original scientific pin f3cfad3 and December label-layout derivative are preserved. This is narrow extreme-resolution control coverage, not a representative agent-benefit cohort.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`

## S09 — These controls occupy a narrow resolution range.

Figure 1 label-layout derivative dated 2026-12-08. The November builder is pinned at 638682d7; its scientific inputs remain at f3cfad3. Only the two Panel A stratum labels are wrapped onto separate stratum, T/F, and count lines. The original PNG and manifest stay unchanged; this derivative has its own output digest. Every scientific manifest field is checked against the historical record. The source manifest gives median d_min 0.895 Å and all 22 accession identities. Point positions express actual resolution. The stored Boolean stratum is inherited enrollment metadata. Do not describe the 20/2 label split as the actual resolution split.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`
- F01BUILD: `data/coscientists/openscientist/slides_2026-11-06/build_figures.py` · build_fig01_cohort_resolution · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b2b230956a960e66d4f2302f5b7755c9c745ff2bc8b09ef525ad999bf3444a2e`

## S10 — Coverage belongs in every generalization.

Ask the room: if every point lies near atomic resolution, what claim can this support about a lower-resolution refinement? Wait briefly for responses. The answer is a scope limit, not a reason to discard the controls. The prospective profile-development coverage remains a separate requirement under issue 1047.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- PROFILE: `ref/research/phenix_stage2_profiles_guards_2026-11-16.md` · development coverage and qualification boundaries · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `a75735f04f4a3964f6433539d7392be2ec3204de683788bf5b6bc07a0bc0f173`

## S11 — Measure what happens to a good starting model.

R-free is a fractional residual, not a percentage point unless explicitly converted. These distributions compare post-refinement values against the deposited baselines used by the historical control protocol. The tools' sample counts differ: PHENIX and Gemmi have 22, REFMAC ANIS has 21 because 9YGW is unevaluable on that path.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S12 — Small median shifts still have a distribution.

Reused Figure 2, pinned to the historical scientific sources. The three medians are PHENIX, Gemmi and REFMAC ANIS in that order. Each path retains its own model/data calculation conventions. The distribution is a control result in this domain; it does not supply an unconditional cross-tool offset band or prove the quality of a new target.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S13 — Keep unavailable cases in the accounting.

The plot does not hide 9YGW by pretending every path has n=22. Coverage is metric- and context-specific. These control measurements motivate checking conventions; they are not independent evidence for every prospective score or a universal comparison threshold.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S14 — A model convention can reverse the apparent direction.

2VXN is a named example with an actual convention contrast. ISOT and ANIS must not be pooled as one REFMAC instrument. This retained control example differs from the unresolved causal decomposition of the later 1SAR START clashscore difference. A mechanism established in one experiment does not transfer to another observable.

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S15 — 2VXN changes sign when its ADP convention changes.

Reused Figure 3. The figure's sign-agreement fractions concern the paired null-control comparison, not agent win rates. Keep the ordinate as fractional ΔR-free and the two REFMAC conventions separate.

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S16 — The comparison must name the model convention.

The dated correction distinguishes a transcription error from a real convention effect. The old assessment summary's +0.0053/+0.0067 strings were incorrect for this null row. The retained endpoints give PHENIX 0.1043→0.1257 and Gemmi 0.1059→0.1279. REFMAC ISOT is 0.1712→0.1590, whereas ANIS is 0.1371→0.1501. The convention change explains the historical sign disagreement; it does not explain the transcription error. This null convention contrast does not certify the separate 2VXN recovery leg, which retained a third-opinion stand-down.

- CORR: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.2: 2VXN unchanged_null narrative · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`
- R11_HOLD: `ref/research/negative_control_round11.md` · Z3 and candidate-leg third-opinion stand-down · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `3810583fa293fe4066fe0ed1a4b07025e21ac6eed974ed8fe087b0e1c6e4f54e`

## S17 — Test recovery against the same reference.

7R2H is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Registered recovery with residual fit offset.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S18 — Read the remaining offset.

Registered recovery with residual fit offset. Recorded recovered verdict: not-degraded; recovery_success=true; F-data=true; fit_degraded=false. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S19 — A registered success can retain an offset.

The classification is reproduced as historical registration evidence; no current criterion binding or new universal quality grade is added. Round 4 reports five registered successes but identifies two as missing-REFMAC fallback artifacts. Its three genuine but marginal examples include 7R2H. We select 7R2H because all three fit channels are present, and contrast it with 6Q01's partial recovery. Neither a small coordinate RMSD nor a favorable label alone establishes complete repair.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S20 — Test recovery against the same reference.

6Q01 is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Partial recovery with residual fit degradation.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S21 — Read the remaining offset.

Partial recovery with residual fit degradation. Recorded recovered verdict: FIT-DEGRADED; recovery_success=false; F-data=true; fit_degraded=true. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S22 — Partial recovery remains measurable.

6Q01 retains recovery_success=false and recovered FIT-DEGRADED under the original Round-4 registration. All three recovered ΔR-free channels exceed their own historical C1 lines. The reduction in raw coordinate displacement is partial recovery, not a fit-restoration pass. This selected illustration does not estimate a cohort success rate or establish agent superiority. No current criterion binding or new universal quality grade is added.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S23 — Separate fit from coordinate recovery.

Pause for the audience: what additional measurement would you need before calling a small coordinate shift a repair? Keep these two named examples within their 22-control parent cohort. Selection illustrates a scientific distinction and does not estimate a success rate. Do not treat the 1SAR Kabsch fit or the later Round-10 solvent protocol as extra points in this comparison.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S24 — Similar coordinate recovery can differ in fit.

The paired panel contains only the recovered states already shown. Fit units are fractions; coordinate units are Å. REFMAC is the historical BREF ISOT convention. No line connects fit to RMSD as if they shared a scale. All shared Cα values are 0.0156 Å for 7R2H and 0.0462 Å for 6Q01. The subset n=114/98 is deliberately not reused. A historical success is not a claim that every diagnostic flag cleared; 7R2H F-data remains true.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S25 — Keep the cases and the cohort together.

The full Round-4 record has 22 completed cases. Five meet the registered success label, but the narrative identifies 9YGW and 8R5K as fallback artifacts and calls 7R2H/6ZWY/9TXE genuine but marginal. This deck does not turn the selected 1-of-2 contrast into a cohort success rate. The actual 22-control population, null distributions, and 2VXN convention contrast retain their own earlier figure sequences.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S26 — Return to the exact subject.

After the recovery controls, return to 1SAR. The START diagnostic concerns scoring populations; the R4 disclosure concerns written output formats. Neither repairs the missing raw provenance of historical fit rows, supplies an R4/R5/R6 diagnostic trajectory, or recovers R7 coordinates. This separation is the same subject-first discipline used in the named recovery figures.

- CASE: `ref/research/refinement_assessment_case_study_2026-10-18.md` · section 2.1 provenance inventory; sections 2.2–2.4 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `8d87b64eec4c7bf17f03424e754ea20a275aff036e499850466bfdfd96250cef`
- OLD1SAR: `data/coscientists/openscientist/slides_2026-11-06/slides.md` · S19–S20: archive and deposition identities · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `faf942f898483cf45aa7760dae909787d51d1508497057843453fc917293a86d`
- TOOLS: `ref/tools_and_measurements_guide.md` · sections 1–9 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `66c379ac73fb20dc9d2b73a0b1aff1b4010643db017370414cbefc8153e45227`

## S27 — Inspect the atoms that actually enter the score.

This is new actual START evidence from PR 1923, not a START→R4→R5→R6 series. Both prepared models contain 2,884 atoms and 1,386 H/D keys. The observer is a separately built repository-owned instrumented Probe source snapshot, checked for stock/observer output equality for the same inputs and flags. It does not attest installed-binary internals or create an independent scientific oracle.

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`

## S28 — Equal denominators can hide different selections.

The pair order is standalone then PHENIX. Standalone native count 2,882 is a supplemental membership check; the legacy occupancy-unfiltered scoring denominator remains 2,884. PHENIX native count 2,884 is its score denominator. Source and target selections each have these counts. The excluded standalone keys are CYS B72 SG and its preparation-added HG, both occupancy 0.30; the retained masks are ogt33 and ogt1. They are prepared-input nodes, not generated phantom nodes. These facts establish a selection difference, not the cause of the full score difference.

- POPRAW: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/populations.json` · /standalone and /phenix: populations, denominator_count, clash_pair_count, clashscore · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `aecce2e6853c52228c67aa217f55381ecf6c4e0112bb4a14defd1a35f22755b2`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S29 — This diagnostic exposes the comparison's limits.

The distinct executables share Probe source lineage. Equal H/D keys do not imply equal H coordinates. causal_decomposition_established and scientific_comparison_admitted remain false. The owned three-oxygen control checks generated-node retention and ambiguous label grouping; it is an implementation control, not another protein result. Failed START Attempts 01–03 remain failed and preserved.

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S30 — A written model is one view of the calculation.

The selected policy is Keep defaults, disclose. Under MAKE HYDR All / HOUT No, riding hydrogens contribute to structure factors while the written PDB is H-free. HOUT No is an output policy, not proof of an H-free internal calculation. Attempt 03 used installed CCP4 REFMAC5 5.8.0431; Attempt 04 used the separately identified instrumented producer. Neither diagnostic is scientifically admitted.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S31 — The two output formats contain different atom populations.

The disclosure census is identical in count across the two retained attempts, but the producer identities remain different. Each mmCIF contains 1,394 H rows: 1,326 occupancy tokens are 1.000 and 68 are 0.000. Those tokens alone do not establish the internal active-scatterer census. Both scientific_admission fields are false and internal_active_scatterer_population_proven is false. This figure is arithmetic on the retained disclosure evidence, not a new native run.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`

## S32 — Output disclosure leaves an open question.

The December disclosure obligation has shipped in repository source. That delivery is narrower than independent REFMAC admission or a complete refinement trajectory. The new START T05 diagnostic concerns a different subject and measurement; it cannot close the held R4 REFMAC gates.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S33 — The 1SAR evidence has several distinct layers.

The fifth part turns these distinctions into reusable reporting. Keep observation dates and correction dates separate. The historical summary metrics remain usable within their documented limits, but the new START capture does not retroactively recover their effective selections or raw outputs. A complete independently checked trajectory is a further scientific deliverable.

- CASE: `ref/research/refinement_assessment_case_study_2026-10-18.md` · section 2.1 provenance inventory; sections 2.2–2.4 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `8d87b64eec4c7bf17f03424e754ea20a275aff036e499850466bfdfd96250cef`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`

## S34 — Synthetic examples exercise the study machinery.

This slide labels Stage 3/4 as synthetic. The retained Stage 4 fixture has 48 constructed targets and schedules, but those counts are implementation accounting rather than enrolled experimental subjects. Technical freezes remain false, provider selection null, actual outcomes empty. Green software checks establish contract behavior, not refinement benefit or agent superiority. The real qualification path is still governed by 1047/1048.

- STAGE4: `ref/research/phenix_stage4_contracts_readiness_2026-11-28.md` · Status and scope; Figure families and retained lineage; Freeze refusal and execution boundary · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `304e9cdfe214abb1ba7dcb4d31444fa7e278cbd363763e78ac59f946d7ca78d0`

## S35 — Retained examples support offline first use.

At the pinned source revision, assess_refinement.py is a fixed retained-example report, not an arbitrary-input scorer. The existing diagnostic replay consumes the full phantom_control01 bundle, including its START parent. Dependency installation is separate from offline replay. The current EVAL→QDS machinery requires explicit subjects and source pins; assessment JSON is not automatically a canonical EvaluationRun. The approved resource work will document and bound these interfaces.

- ASSESS: `scripts/assess_refinement.py` · main: --output-json retained assessment interface · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `ecfc6f16f9e5b1c845427934036e8f0efd8274c15d8145467444cbca9fb0628d`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- QDS: `ref/quality_reporting.md` · section 5: current QDS implementation · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S36 — The approved roadmap supports reuse.

This is the active owner-approved engineering roadmap recorded on 2026-12-08, not a claim that these deliveries were already on scientific source commit 638682d7. The presentation and first-use branches proceed first; the job/report adapter follows the frozen resource API. A separate result-free qualification packet distinguishes implementable bindings, live choices and prerequisites. Per-PR review, green reviewed-head Linux/macOS CI, and explicit merge approval still apply. No native campaign, paid provider call, held-out enrollment, external publication, or scientific hold release is implied. See this package's questions.md and the current NEXT_TASKS.md.


## S37 — Stronger claims need specific new evidence.

These are claim-specific prerequisites. Optional causal decomposition need not block the methods presentation or offline reporting. The current REFMAC F3/Attempt-05 hold remains. A complete 1SAR trajectory can explicitly target START/R4/R5/R6; inclusion of R7 additionally needs the absent coordinates. The prospective comparison requires its real input and configuration qualification, and no superiority outcome is available from synthetic Stage 3/4 fixtures.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- STAGE4: `ref/research/phenix_stage4_contracts_readiness_2026-11-28.md` · Status and scope; Figure families and retained lineage; Freeze refusal and execution boundary · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `304e9cdfe214abb1ba7dcb4d31444fa7e278cbd363763e78ac59f946d7ca78d0`
- REFMAC: `ref/research/1sar_rerun_2026_11_09_contract_assessment.md` · admission gates and section 6.3 witness requirements · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `bec85a39d339aa28564e9f5825b2fabe8df5c4489eac94b84dfe46e2b0bbf681`

## S38 — Contributions.

Keep this Contributions slide visible during questions. Repeat the promise and recurring phrase: a score needs its comparison context. The case-series package organizes retained evidence; it adds no experiment or new scientific grade. Historical recovery labels, incomplete 1SAR fit provenance, one-subject START diagnostics and unproven internal R4 scatterer population remain explicit. Suggested final words: The case reports show what was compared and which evidence is still missing.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
