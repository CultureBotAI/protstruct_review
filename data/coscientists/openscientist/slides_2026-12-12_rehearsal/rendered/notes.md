# What did protein refinement change? — 12 December 2026

About 30 minutes; sources retain their own measurement dates.

## S01 — What did refinement change?

About 30 minutes for structural-biology and scientific-workflow researchers. Promise: after these cases, listeners can identify the model, comparison and evidence behind a refinement claim. Start with 1SAR immediately. Repeat: a score needs its comparison context. The control outcomes and 2VXN sign change were already in the released edition; the new evidence is the baseline identity record. This is an offline rehearsal report, with no new experiment. Keep room lights up and point with labels already in the figures.

- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`
- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`
- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`
- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`

## S02 — Start with the model we actually have.

First named case: 1SAR ribonuclease Sa. The archived data are at 2.50 Å; the deposited reference is 1.80 Å. The actual START is the comparison baseline. Historical PHENIX fit rows lack complete raw-output/effective-selection evidence and do not constitute an independent trajectory. The next figure reads only numerical carriers of the frozen assessment, following the dated correction for R7 attribution.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S03 — 1SAR changed by a measurable amount.

The panel shows selected retained stages: START, packaged R4, R5 and R6. Retained R2 and R3 intermediates are not shown. Their archived models are data/1sar_round2.pdb and data/1sar_round3.pdb. R7 is an unavailable-coordinate box, with no plotted R-free value. Historical PHENIX values are 0.3956, 0.2116, 0.2104 and 0.2068; no independent before/after fit grade follows. The 192-Cα START-to-R4 comparison is Kabsch-superposed RMSD 0.4191 Å, or raw 0.4229 Å. HOH inventory changes from 0 to 146. These inventory/displacement measurements do not by themselves establish improved model quality.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S04 — 1SAR change is measurable.

Name the evidence type before interpreting direction: inventory and displacement derive from retained coordinates; R-free values are historical PHENIX reports with missing raw-output/effective-selection context. The historical fit reduction is descriptive and has no newly assigned independent quality verdict. The deposited entry does not supply a deposited R-free. The source correction withdraws the old claim that the log certified restored B:97:SO4 or 1,654 heavy atoms.

- CASE_NUM: `ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json` · /case_study_1sar/provenance and /change_relative_to_input numeric fields only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245`
- CASE_FIX: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.1: corrected R7 attribution and archive-absence boundary · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`

## S05 — Does a small coordinate offset mean recovery?

Move straight from 1SAR to the paired control panel. Ask the audience whether close coordinates alone would convince them that refinement succeeded; allow a short pause. Each recovered state is compared with its own deposited baseline, separately within each tool. These are two selected native controls, not an agent treatment or a success-rate sample. The all-shared Cα metric is raw, without superposition; its denominator was not retained. It differs from the 1SAR Kabsch comparison. The retained Gemmi estimator uses sfcalc --scale-to plus work-fitted 20-bin post-rescaling. That does not prove upstream scaling was work-only, and the direct-summation R-work envelope does not grade these R-free values. Do not average the three channels into a consensus score.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S06 — Close coordinates can retain different fit offsets.

The paired panel shows the recovered 7R2H and 6Q01 states. The following panels unpack each case's perturbation and recovery. Fit units are fractions; coordinate units are Å. REFMAC is the historical BREF ISOT convention. No line connects fit to RMSD as if they shared a scale. All shared Cα values are 0.0156 Å for 7R2H and 0.0462 Å for 6Q01. The subset n=114/98 is deliberately not reused. A historical success is not a claim that every diagnostic flag cleared; 7R2H F-data remains true.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S07 — The historical rule separates these outcomes.

The C1 fit-degradation rule required all three offsets above their own historical thresholds. For recovered 7R2H, only PHENIX is below its line; F-data remains true while combined fit_degraded is false. For 6Q01 all three remain above their lines. Preserve recovery_success=true versus false and the historical verdicts. Do not read the selected one-of-two contrast as a cohort rate, or use the unmasked counts as all-shared denominators. The next two panels unpack these already published cases.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S08 — 7R2H recovers with a remaining fit offset.

7R2H is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Registered recovery with residual fit offset.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S09 — 7R2H retains a small fit offset after recovery.

Registered recovery with residual fit offset. Recorded recovered verdict: not-degraded; recovery_success=true; F-data=true; fit_degraded=false. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S10 — 7R2H passes the historical combined rule.

The classification is reproduced as historical registration evidence; no current criterion binding or new universal quality grade is added. Round 4 reports five registered successes but identifies two as missing-REFMAC fallback artifacts. Its three genuine but marginal examples include 7R2H. We select 7R2H because all three fit channels are present, and contrast it with 6Q01's partial recovery. Neither a small coordinate RMSD nor a favorable label alone establishes complete repair. Recorded fields: recovery_success=true; recovered verdict not-degraded; F-data=true; fit_degraded=false. These historical fields remain unchanged.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S11 — 6Q01 retains fit degradation after recovery.

6Q01 is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. Partial recovery with residual fit degradation.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S12 — 6Q01 leaves a larger fit offset.

Partial recovery with residual fit degradation. Recorded recovered verdict: FIT-DEGRADED; recovery_success=false; F-data=true; fit_degraded=true. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S13 — 6Q01 exceeds all three historical fit limits.

6Q01 retains recovery_success=false and recovered FIT-DEGRADED under the original Round-4 registration. All three recovered ΔR-free channels exceed their own historical C1 lines. The reduction in raw coordinate displacement is partial recovery, not a fit-restoration pass. This selected illustration does not estimate a cohort success rate or establish agent superiority. No current criterion binding or new universal quality grade is added. Recorded fields: recovery_success=false; recovered verdict FIT-DEGRADED; F-data=true; fit_degraded=true. These historical fields remain unchanged.

- ROUND4: `ref/research/data/negative_control_round4_recover.json` · /run/fit_thresholds; /rows[pdb_id=7R2H|6Q01] · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf`
- R4_READOUT: `ref/research/negative_control_round4.md` · V2 readout: genuine but marginal successes; missing-REFMAC fallback · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `55ac6913d51b208f77f356ecd9252a02ae9247693932928884ebb200a715ed87`
- SHIFT_METHOD: `scripts/bench_negative_control.py` · unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa`
- C1_METHOD: `scripts/bench_recover_leg.py` · fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f`
- R4_CONV: `ref/thresholds_and_standards.md` · section 6: FIT thresholds — ISOT convention, history rounds 3–8 · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc`

## S14 — Now change the evaluator convention.

2VXN is a named example with an actual convention contrast. ISOT and ANIS must not be pooled as one REFMAC instrument. This retained control example differs from the unresolved causal decomposition of the later 1SAR START clashscore difference. A mechanism established in one experiment does not transfer to another observable.

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S15 — The same case changes sign within REFMAC.

Reused Figure 3. The figure's sign-agreement fractions concern the paired null-control comparison, not agent win rates. Keep the ordinate as fractional ΔR-free and the two REFMAC conventions separate.

- F03: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig03_r9_isot_vs_anis_paired] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S16 — Each convention needs its own baseline.

Explain ADPs aloud: atomic displacement parameters describe the spread of an atom's position. Isotropic treatment uses a spherical description and collapses deposited ANISOU; anisotropic treatment retains directional information on both sides. This existing result is a same-case, within-REFMAC comparison, with its own baseline and endpoint for each convention. PHENIX is 0.1043→0.1257 (+0.0214); Gemmi is 0.1059→0.1279 (+0.0220), each within its own estimator. The panel covers 21 paired structures; 9YGW is unavailable for REFMAC. Directional agreement 17/21→20/21 is not an agent win rate or independent quality grade. The separate 2VXN recovery leg retains its third-opinion stand-down. The 1SAR clashscore discrepancy remains unresolved.

- CORR: `ref/research/refinement_assessment_source_corrections_2026-11-09.md` · section 1.2: 2VXN unchanged_null narrative · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `23f67bf1cc008297a51c834f09f3831af74dabdf88c3fcd75e4470dac9c367ce`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`
- R11_HOLD: `ref/research/negative_control_round11.md` · Z3 and candidate-leg third-opinion stand-down · origin `f712398303dd4de02c00382bb55789d6c57a9361` · SHA-256 `3810583fa293fe4066fe0ed1a4b07025e21ac6eed974ed8fe087b0e1c6e4f54e`

## S17 — What did the recovered baseline files add?

This is the actual addition since the released case deck: the December 12 identity record. The four roles are model PDB, MTZ, structural CIF and validation XML; the CIF is not a ligand-restraint dictionary. A whole-file identity match confirms the retained bytes against a historical declaration. It does not parse the scientific contents, verify reflection membership or produce an independent measurement. The next panel is a compact view of all twelve recorded comparisons.

- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- BASEGAP: `ref/research/control_baseline_identities_2026-12-12.md` · Identity result, later MTZ lineage and bounded endpoint-search limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `5816ec8de397ec6b418bb0c4f7cc3febb770dbdd76e727c68eeb4bc5221f4132`

## S18 — Ten files match their historical references.

Read the 2VXN row first: its PDB and MTZ match direct Round-9 declarations; structural CIF and XML match enrollment declarations. For 7R2H and 6Q01, the PDB/CIF/XML match enrollment references used by the Round-4 matrix, not authenticated execution-time Round-4 hashes. Each MTZ matches a later Round-8 post-write hash. The Round-6 hash recorded after column stripping matches the Round-8 pre-write hash. The MTZ hash from before stripping is missing, so this chain cannot be linked to Round 4. Historical refined endpoints were not located in the bounded search. All scientific-admission, endpoint and study-qualification flags remain false.

- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- BASEGAP: `ref/research/control_baseline_identities_2026-12-12.md` · Identity result, later MTZ lineage and bounded endpoint-search limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `5816ec8de397ec6b418bb0c4f7cc3febb770dbdd76e727c68eeb4bc5221f4132`

## S19 — The recovered files establish baseline identity.

The missing endpoints are the Round-4 perturbed/recovered models for 7R2H and 6Q01 and the Round-9 regenerated 2VXN endpoint. Absence is bounded by the recorded cache/project/agent-work/temporary-path search, which included ignored files; archive contents, Git object stores and unrelated directories were unsearched. This is not a global absence claim. The earlier qualification matrix remains an exact snapshot of its pending-review state at authoring; the merged December 12 identity record supplies the later file-availability update. QUAL_CURRENT identifies the corrected method/provenance qualification at a separate landed revision. Those corrections do not change these file matches or endpoint-search limits. Neither hashes nor stored directional agreement closes independent-oracle, population or full-trajectory qualification.

- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- BASEGAP: `ref/research/control_baseline_identities_2026-12-12.md` · Identity result, later MTZ lineage and bounded endpoint-search limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `5816ec8de397ec6b418bb0c4f7cc3febb770dbdd76e727c68eeb4bc5221f4132`
- QUAL: `data/coscientists/openscientist/slides_2026-12-12_rehearsal/sources/retained_case_evaluator_qualification_2026-12-12.md` · Exact archival copy of ref/research/retained_case_evaluator_qualification_2026-12-12.md; Retained case, endpoint, evaluator and population qualification limits; 1NAR unresolved · origin `70b30e21f7904510ea9e3721671ce0ad69bc8a3f` · SHA-256 `254c480ec72bc7fc979e5bc87520498385e9ec891f6ea6da6dfbd81f210b1a72`
- QUALDATA: `data/coscientists/openscientist/slides_2026-12-12_rehearsal/sources/retained_case_evaluator_qualification_2026-12-12.json` · Exact archival copy of ref/research/data/retained_case_evaluator_qualification_2026-12-12.json; Structured case, source, population and missing-evidence matrix; later baseline record remains separate · origin `70b30e21f7904510ea9e3721671ce0ad69bc8a3f` · SHA-256 `1e8bb44f3e6315abbc8a5667cfb3771018c43ddd72f4270e9b615a91da8f64f6`
- QUAL_CURRENT: `ref/research/retained_case_evaluator_qualification_2026-12-12.md` · Historical 1SAR coordinate and fit groups; 2VXN convention group and separate cohort aggregate; Raw-control availability and remaining qualification · origin `519a6a9f09e307dcf54433aee240a18efa7e51fb` · SHA-256 `7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de`

## S20 — Where do these controls sit in the population?

The named recovery cases come from this actual enrolled 22-protein control set. Actual resolution and inherited labels are separate fields. The original scientific pin f3cfad3 and December label-layout derivative are preserved. This is narrow extreme-resolution control coverage, not a representative agent-benefit cohort.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`

## S21 — These controls occupy a narrow resolution range.

Figure 1 label-layout derivative dated 2026-12-08. The November builder is pinned at 638682d7; its scientific inputs remain at f3cfad3. Only the two Panel A stratum labels are wrapped onto separate stratum, T/F, and count lines. The original PNG and manifest stay unchanged; this derivative has its own output digest. Every scientific manifest field is checked against the historical record. The source manifest gives median d_min 0.895 Å and all 22 accession identities. Point positions express actual resolution. The stored Boolean stratum is inherited enrollment metadata. Do not describe the 20/2 label split as the actual resolution split.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- COHORT: `ref/research/data/negative_control_round2_enrolled.json` · /entries · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da`
- F01BUILD: `data/coscientists/openscientist/slides_2026-11-06/build_figures.py` · build_fig01_cohort_resolution · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b2b230956a960e66d4f2302f5b7755c9c745ff2bc8b09ef525ad999bf3444a2e`

## S22 — Coverage belongs in every generalization.

Ask the room: if every point lies near atomic resolution, what claim can this support about a lower-resolution refinement? Wait briefly for responses. The answer is a scope limit, not a reason to discard the controls. The prospective profile-development coverage remains a separate requirement under issue 1047.

- F01: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig01_cohort_resolution] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- PROFILE: `ref/research/phenix_stage2_profiles_guards_2026-11-16.md` · development coverage and qualification boundaries · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `a75735f04f4a3964f6433539d7392be2ec3204de683788bf5b6bc07a0bc0f173`

## S23 — How much drift occurs without deliberate damage?

R-free is a fractional residual, not a percentage point unless explicitly converted. These distributions compare post-refinement values against the deposited baselines used by the historical control protocol. The tools' sample counts differ: PHENIX and Gemmi have 22, REFMAC ANIS has 21 because 9YGW is unevaluable on that path.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- R9: `ref/research/data/negative_control_round9_anis.json` · regenerated null rows and j2_anis · origin `f3cfad326f28ddbf652dcdb0c5858443bee6e413` · SHA-256 `d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46`

## S24 — Small median shifts still have a distribution.

Reused Figure 2, pinned to the historical scientific sources. The three medians are PHENIX, Gemmi and REFMAC ANIS in that order. Each path retains its own model/data calculation conventions. The distribution is a control result in this domain; it does not supply an unconditional cross-tool offset band or prove the quality of a new target.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`

## S25 — Keep unavailable cases in the accounting.

The plot does not hide 9YGW by pretending every path has n=22. Coverage is metric- and context-specific. These control measurements motivate checking conventions; they are not independent evidence for every prospective score or a universal comparison threshold.

- F02: `data/coscientists/openscientist/slides_2026-11-06/figures.json` · figures[id=fig02_r9_null_delta_rfree] · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `01175ce2734852596d3154a1772c66ee131279f8d2c9a8e07e587deeec4e144d`
- GUIDE: `ref/quality_reporting.md` · State the question and identify the evidence; sections 2–3 · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `beee88355894f3a26e2b1c84661bb1a75e81039b55a616c516e99177a1ce5bd2`

## S26 — Return to 1SAR: which atoms enter the calculation?

After the recovery controls, return to 1SAR. The START diagnostic concerns scoring populations; the R4 disclosure concerns written output formats. Neither repairs the missing raw provenance of historical fit rows, supplies an R4/R5/R6 diagnostic trajectory, or recovers R7 coordinates. This separation is the same subject-first discipline used in the named recovery figures.

- CASE: `ref/research/refinement_assessment_case_study_2026-10-18.md` · section 2.1 provenance inventory; sections 2.2–2.4 · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `8d87b64eec4c7bf17f03424e754ea20a275aff036e499850466bfdfd96250cef`
- OLD1SAR: `data/coscientists/openscientist/slides_2026-11-06/slides.md` · S19–S20: archive and deposition identities · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `faf942f898483cf45aa7760dae909787d51d1508497057843453fc917293a86d`
- TOOLS: `ref/tools_and_measurements_guide.md` · sections 1–9 · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `66c379ac73fb20dc9d2b73a0b1aff1b4010643db017370414cbefc8153e45227`

## S27 — Inspect the atoms that actually enter the score.

The START population diagnostic predates this rehearsal. T05 is the harness geometry-validation task; this panel concerns contact scoring. The same prepared-atom count can conceal different selected atoms. This is one exact START subject, not a START-to-final diagnostic trajectory. Preserve actual producer identities, shared Probe lineage and the explicit lack of independent-oracle admission.

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`

## S28 — Equal denominators can hide different selections.

The pair order is standalone then PHENIX. Standalone native count 2,882 is a supplemental membership check; the legacy occupancy-unfiltered scoring denominator remains 2,884. PHENIX native count 2,884 is its score denominator. Source and target selections each have these counts. The excluded standalone keys are CYS B72 SG and its preparation-added HG, both occupancy 0.30; the retained masks are ogt33 and ogt1. They are prepared-input nodes, not generated phantom nodes. These facts establish a selection difference, not the cause of the full score difference.

- POPRAW: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/populations.json` · /standalone and /phenix: populations, denominator_count, clash_pair_count, clashscore · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `aecce2e6853c52228c67aa217f55381ecf6c4e0112bb4a14defd1a35f22755b2`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S29 — This diagnostic exposes the comparison's limits.

Both records retain independent_oracle=false. The distinct executables share Probe source lineage. Equal H/D keys do not imply equal H coordinates. causal_decomposition_established and scientific_comparison_admitted remain false. The owned three-oxygen control checks generated-node retention and ambiguous label grouping; it is an implementation control, not another protein result. Failed START Attempts 01–03 remain failed and preserved.

- POP: `ref/research/1sar_t05_native_population_results_2026-12-06.md` · Observed START populations; Provenance and limits · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `0243b45bd1d8d1b1233accc8d460b04dcc8ee4cbffd7f90acacfaf102f497117`
- POPCMP: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json` · /equal_dimensions; hydrogen_coordinates_equal; causal_decomposition_established; scientific_comparison_admitted · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8`

## S30 — A written model is one view of the calculation.

The selected policy is Keep defaults, disclose. Under MAKE HYDR All / HOUT No, riding hydrogens contribute to structure factors while the written PDB is H-free. HOUT No is an output policy, not proof of an H-free internal calculation. Attempt 03 used installed CCP4 REFMAC5 5.8.0431; Attempt 04 used the separately identified instrumented producer. Neither diagnostic is scientifically admitted.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S31 — The two output formats contain different atom populations.

The disclosure census is identical in count across the two retained attempts, but the producer identities remain different. Each mmCIF contains 1,394 H rows: 1,326 occupancy tokens are 1.000 and 68 are 0.000. Those tokens alone do not establish the internal active-scatterer census. Both scientific_admission fields are false and internal_active_scatterer_population_proven is false. This figure is arithmetic on the retained disclosure evidence, not a new native run.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`

## S32 — Output disclosure leaves an open question.

The December disclosure obligation has shipped in repository source. That delivery is narrower than independent REFMAC admission or a complete refinement trajectory. The new START T05 diagnostic concerns a different subject and measurement; it cannot close the held R4 REFMAC gates.

- HOUT: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json` · /policy; /attempts; /internal_active_scatterer_population_proven · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `b8ea899e0afa13d40742ebb2a75940f7cba2bc6521802a4f0f77bc4c4a69ef4f`
- HPOL: `data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/slides.md` · S20h hydrogen disclosure and producer distinction · origin `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` · SHA-256 `f70183076e7deff647aa85bc0bec8ee8dfd44649997167e79012a97e8538a862`

## S33 — The pilot lost part of its comparison domain.

This is the December 9 one-cycle START reporting pilot, distinct from historical R4/R5/R6 and unretained R7. HKL identifies a reflection. The canonical audit's domain includes finite F, including zero or negative values, finite positive SIGF and explicitly encoded flags. The work count changed 6505→6494 while free remained 723. The fourteen added all-NaN rows refer only to selected F-obs, SIGF-obs and R-free-flags, not every column in the combined exported MTZ. Surviving-intersection agreement and an unchanged free count do not establish retention of the input domain. This finding blocks a benefit inference from this pilot.

- PILOT: `ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json` · /capture_report/reflection_retention/audit; /capture_report/execution_evidence · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `6dc28118321ba72e1388fdf2a0c27eabb3dc9696194772910a84545465b0cb7f`
- PILOTRUN: `ref/research/phenix_installed_reporting_pilot_2026_12_09_results.md` · Run and original outcome; Reflection and claim limits; Installed acceptance checkpoint · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `0202b824d0676248f5f3680e68c96a7fd33530853570b5bd9e03e21db6f9798f`

## S34 — A completed process can still fail the scientific check.

The original collector reported that the persisted report contradicted replayed evidence. The diagnosed issue was a tuple-versus-JSON representation mismatch in collector-owned report handling. Corrected offline replay reproduced the persisted report without a new native execution. That operational repair did not modify the canonical retention implementation or its scientific result. Installed Python, CLI and read-only MCP acceptance concerns the reporting interface; no PHENIX agent controller ran. Hashes and process receipts do not attest the loaded runtime or establish independent refinement benefit. Do not splice this pilot output into the historical 1SAR fit sequence.

- PILOT: `ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json` · /capture_report/reflection_retention/audit; /capture_report/execution_evidence · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `6dc28118321ba72e1388fdf2a0c27eabb3dc9696194772910a84545465b0cb7f`
- PILOTRUN: `ref/research/phenix_installed_reporting_pilot_2026_12_09_results.md` · Run and original outcome; Reflection and claim limits; Installed acceptance checkpoint · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `0202b824d0676248f5f3680e68c96a7fd33530853570b5bd9e03e21db6f9798f`

## S35 — A score needs its comparison context.

Cycle the recurring phrase here. The source-bound manuscript table provides the editorial claim map for the existing panels; it is archived at its exact pending-review commit without changing its status. The later baseline identity record updates file availability only. These cases teach how to scope a claim rather than supplying a general agent-benefit estimate. Treat PHENIX, the retained Gemmi estimator, REFMAC, contact scoring and coordinate displacement as distinct measurements with their own selections and provenance.

- MANUSCRIPT: `data/coscientists/openscientist/slides_2026-12-12_rehearsal/sources/manuscript_case_figure_claims_2026-12-11.md` · Exact archival copy of ref/research/manuscript_case_figure_claims_2026-12-11.md; Main figure sequence; Exact recovery measurements; Supporting diagnostic panels · origin `7fe79c5a3ad5f4117fadd62f35892f73f31c9eae` · SHA-256 `a8e072915113d2b69a614fc51663acf4459e70b1a66a1ca65e51a75ab4df09b6`
- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- PILOT: `ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json` · /capture_report/reflection_retention/audit; /capture_report/execution_evidence · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `6dc28118321ba72e1388fdf2a0c27eabb3dc9696194772910a84545465b0cb7f`

## S36 — The next claim needs specific missing evidence.

Use QUAL_CURRENT and QUALDATA_CURRENT for current method/provenance qualification. The archived QUAL/QUALDATA preserve the earlier source version. The matrix distinguishes endpoint identity, effective settings, scientific populations, runtime and independent evidence. Matching baselines does not complete those categories. For 7R2H/6Q01 the missing MTZ hash from before column stripping prevents a link to Round 4; for 2VXN the regenerated endpoint is unlocated. For historical 1SAR, original raw fit outputs and effective selections remain incomplete, and R7 coordinates are not retained in the archive. 1NAR is a distinct unresolved case and must not inherit 1SAR evidence. Prospective agent-versus-baseline population work needs its own approved enrollment and comparison design; this rehearsal does not start it or release any hold.

- QUAL_CURRENT: `ref/research/retained_case_evaluator_qualification_2026-12-12.md` · Historical 1SAR coordinate and fit groups; 2VXN convention group and separate cohort aggregate; Raw-control availability and remaining qualification · origin `519a6a9f09e307dcf54433aee240a18efa7e51fb` · SHA-256 `7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de`
- QUALDATA_CURRENT: `ref/research/data/retained_case_evaluator_qualification_2026-12-12.json` · /rows; /scope; /new_scientific_measurements · origin `519a6a9f09e307dcf54433aee240a18efa7e51fb` · SHA-256 `4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd`
- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- BASEGAP: `ref/research/control_baseline_identities_2026-12-12.md` · Identity result, later MTZ lineage and bounded endpoint-search limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `5816ec8de397ec6b418bb0c4f7cc3febb770dbdd76e727c68eeb4bc5221f4132`

## S37 — Make the next report easy to audit.

This is a reporting recommendation supported by the worked examples, not a new readiness or scientific-admission claim. The deck retains original panel bytes, source dates, numerical summaries and historical verdicts. QUAL_CURRENT records the corrected method and producer provenance; its archived predecessor is retained separately. The deck also provides a slide-by-slide source and claim manifest so that future editorial changes remain reviewable. Ask the audience which missing observation would most change their interpretation of one case. Use the final contributions slide during discussion. Suggested pacing: 1SAR 3 minutes, controls 7, 2VXN 3, baseline identity 3, cohort/null 3, diagnostics 5, pilot and implications 6.

- MANUSCRIPT: `data/coscientists/openscientist/slides_2026-12-12_rehearsal/sources/manuscript_case_figure_claims_2026-12-11.md` · Exact archival copy of ref/research/manuscript_case_figure_claims_2026-12-11.md; Main figure sequence; Exact recovery measurements; Supporting diagnostic panels · origin `7fe79c5a3ad5f4117fadd62f35892f73f31c9eae` · SHA-256 `a8e072915113d2b69a614fc51663acf4459e70b1a66a1ca65e51a75ab4df09b6`
- QUAL_CURRENT: `ref/research/retained_case_evaluator_qualification_2026-12-12.md` · Historical 1SAR coordinate and fit groups; 2VXN convention group and separate cohort aggregate; Raw-control availability and remaining qualification · origin `519a6a9f09e307dcf54433aee240a18efa7e51fb` · SHA-256 `7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de`
- PILOTRUN: `ref/research/phenix_installed_reporting_pilot_2026_12_09_results.md` · Run and original outcome; Reflection and claim limits; Installed acceptance checkpoint · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `0202b824d0676248f5f3680e68c96a7fd33530853570b5bd9e03e21db6f9798f`

## S38 — Contributions.

Keep this slide visible for questions. Repeat: a score needs its comparison context. The concrete contribution is an auditable case report: another reader can locate the model and baseline, identify the measurement, and see what evidence is still missing. The scientific observations and control panels were retained before this rehearsal; the new evidence is the December 12 file-identity record. No agent superiority, universal evaluator offset, independent fit trajectory or complete population qualification follows. Final words: Each claim in this case report can be traced to the comparison that supports it.

- MANUSCRIPT: `data/coscientists/openscientist/slides_2026-12-12_rehearsal/sources/manuscript_case_figure_claims_2026-12-11.md` · Exact archival copy of ref/research/manuscript_case_figure_claims_2026-12-11.md; Main figure sequence; Exact recovery measurements; Supporting diagnostic panels · origin `7fe79c5a3ad5f4117fadd62f35892f73f31c9eae` · SHA-256 `a8e072915113d2b69a614fc51663acf4459e70b1a66a1ca65e51a75ab4df09b6`
- BASEID: `ref/research/data/control_baseline_identities_2026-12-12.json` · /entries; /summary; /missing_endpoints; /limits · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `a388933f652d8215ea402e841f08392fd82e546864e33c9a1d7c8da9e0db0711`
- PILOT: `ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json` · /capture_report/reflection_retention/audit; /capture_report/execution_evidence · origin `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00` · SHA-256 `6dc28118321ba72e1388fdf2a0c27eabb3dc9696194772910a84545465b0cb7f`
