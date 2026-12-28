# Gate A analysis candidate for development

**DQ08 / DC6.** Twelve synthetic tests exercise a computational example for #1048. The owner left the multiplicity family and missing-outcome handling open. Both examples below are unselected and await scientific review. Operating characteristics and real evidence joins remain unassessed. [Governing U03, U07, U08 and U10 selections](phenix_step1_user_selections_2026-11-15.md) · [DC6 decision register](phenix_development_qualification_2026-12-08.md#dc6--six-live-analysis-conventions)

## 1. Example multiplicity family

`gate_a_physical_v1` has **56 slots**. Cross four ordered arm pairs `{1a, 1b} × {3b-plus-readyset, 3b-refine-only}` with PHENIX model_vs_data WK1995 and work-fitted 20-bin Gemmi. Each pair and evaluator has four clean-null and three perturbation-recovery hypotheses in the comparative workflow with a null cell ID. Estimate effects separately in each block. Arm 3a is secondary. Raw Gemmi, R-sleep, track (iii), tier/spline displays and ordinal tests are diagnostic.

Let δ be the candidate’s final-minus-start R-free change minus the reference’s change for the same target, track, evaluator and free HKLs, in R fractions. Estimate location θ by the median of all target Walsh averages including the diagonal. Use inclusive exact signed-rank tails on **physical δ centered at each boundary**. Mid-rank absolute ties, split zeros equally and condition on nonzero magnitudes with equiprobable signs. An all-zero vector is unavailable. Calibration assumes independent targets and symmetry about a common location across tiers, allowing tier-specific scale.

| Slot | Null and raw p | Further evidence for a claim |
| --- | --- | --- |
| Difference, both tracks | θ = 0, two-sided | Superiority also requires §6 |
| NI, both tracks | θ ≥ +0.0030, lower tail at +0.0030 | Upper 97.5% bound ≤ +0.0030 |
| Equivalence, both tracks | θ ≤ −0.0030 or θ ≥ +0.0030. Use the larger of the upper tail at the lower margin and the lower tail at the upper margin | Both endpoints of the 95% BCa interval within [−0.0030, +0.0030] |
| Stability, clean-null only | θ ≥ +0.0015, lower tail at +0.0015 | Upper 97.5% bound ≤ +0.0015 |

Use two-sided p directly. Map directional p, including the equivalence maximum, to `min(1, 2p)` to apply the 0.025 directional cutoff on a common 0.05 scale. Sort all 56 inputs. At step j, take the cumulative maximum of `(57 − j) × input[j]`, capped at 1. Reject at adjusted value ≤ 0.05. Retain raw p, side, common-scale input and adjusted value. An unavailable p stays null with Holm input 1. A missing or extra slot invalidates the family.

## 2. Example convention for missing continuous outcomes

The Hodges–Lehmann estimate covers every scheduled target once. Use the marginal 95% BCa interval with 10,000 within-tier target-cluster draws, seed 1048, and Stage 4 stratified delete-one acceleration. Its upper endpoint supplies the 97.5% bound.

One failed or incommensurable operand withholds the pair’s point, interval, physical tests and spline. An absent scheduled row fails validation. A third-arm failure affects ranks while leaving a complete pair measurable. Report completed and scheduled counts. Every interval-dependent claim requires an available BCa interval with `ci_low < ci_high`. Report the descriptive point if defined.

## 3. Human weights

Gate A contains five computational arms. Gate B retains its separate target-by-refiner clusters. The selection and weights for owner, overlap and blinded-repeat sessions are deferred to DC7 before human inference.

## 4. Full-denominator ranks and near ties

Within each scheduled target, evaluator, track and cell, sort valid changes ascending with canonical arm order for exact ties. Anchor each group at its smallest value. Admit successive values while the binary64 span is ≤ 10⁻⁶ and assign their occupied mid-rank. Every terminal failure or incommensurability receives `K_valid + (K_fail + 1)/2`. Three valid arms and two failures put both failures at 4.5. Five failures give rank 3 to all five. Publish all eight U08 status counts and completion rates by arm and tier.

Co-report the two-sided exact z-split Wilcoxon test on paired arm **rank differences** and the tie-corrected five-arm Friedman statistic with an upper-tail χ²₄ reference. Mark degenerate tests unavailable. Ranks enter only the ordinal diagnostics.

## 5. Paired resolution response

Fit δ on positive `d_min` in Å by equal-target ordinary least squares. Use six cardinal natural cubic functions at **0.9, 1.5, 1.7, 2.8, 3.0 and 3.5 Å**. Each equals one at its knot and zero at the other five. Their sum is one. The six coefficients are knot heights in R fractions. Use zero penalty and no extra intercept or rescaling. Set endpoint second derivatives to zero and continue linearly along each endpoint tangent. Report only over the observed range.

Require two scheduled targets in each of the five adjacent knot intervals, left-closed and right-open with 3.5 included in the last. Tail observations contribute to the fit only. Refuse the fit if any interval lacks support, the design rank is below six, or the smallest singular value is ≤ 10⁻¹¹ times the largest. Keep the refusal reason. The candidate has no fallback fit or spline-based hypothesis claim.

## 6. Superiority and T05 population completeness

For each track and arm pair, **both** co-primary evaluators must reject the difference slot, have a point ≤ −0.0020 and have an upper 97.5% bound strictly below zero. Reconcile each to the full prespecified target roster. For every target, channel and applicable population require candidate ≤ reference ≤ common START on unrounded, lower-is-better readouts. A single increase vetoes superiority. Equality clears that comparison. U10’s per-move allowances serve the work-only controller.

| Required readouts | Evidence for each START and endpoint |
| --- | --- |
| Standardized Reduce nuclear no-flip + Probe clashscore and separate as-output Probe clashscore | Preparation, native selected atom keys, source/target masks, clash numerator and counted denominator per branch, in clashes per 1,000 atoms |
| PHENIX CDL and Gemmi CLIBD_MON bond and angle RMSD, plus Gemmi bond and angle RMSZ | Dictionary and effective settings, keyed eligible restraint instances and weights. Keep Å, degrees and dimensionless Z separate |
| Ramachandran outliers, percent | Qualified classifier, keyed eligible residues, classifications, exclusions and denominator |

Prespecify membership independently of the readouts. Require a full population for every channel plus all declared subpopulations. Match producer, dictionary, preparation and role-qualified member keys across stages. Empty or undefined populations, unresolved eligible restraints, missing channels, nonfinite values and equal-count substitutions all withhold superiority. A smaller restraint deviation alone cannot establish better geometry. The fixture checks supplied keys. Native numerator/denominator reconstruction, input and producer provenance, and independent qualification of each parser and eligible population still require DQ05 evidence. [Readout qualification](development_control_readouts_2026-12-19.md#evaluator-and-selector-evidence-still-needed)

Review #2169 corrected the positive fixture to use a member of the same target and channel’s full population. The checker requires this containment for every declared subpopulation. The negative test substitutes a member from another target or channel in both the plan and all three readings. Both substitutions withhold superiority.

## Proposed calibration checks

| Check | Prospective acceptance on owned synthetic data |
| --- | --- |
| Arithmetic | Independently enumerate signs for ≤ 10 targets with zeros and ties. Require exact tail counts and matching Holm decisions at and one float above each boundary. Require independently enumerated Walsh point and fixed-draw BCa endpoints within 10⁻¹² R fraction. Recover known linear and curved spline knot heights within 10⁻¹² and every specified refusal exactly. |
| False positives | Use 20,000 seeded 48-target panels per scenario, 12 per tier, with Gaussian or symmetric heavy-tailed errors and tier scales 0.001, 0.002, 0.004 and 0.006. Cross independent versus shared arm errors across tracks/evaluators with zero shifts, U03 boundaries and mixed true/false nulls. Count any false rejection per panel across all 56 slots. Require the one-sided 95% binomial upper bound ≤ 0.055 overall and ≤ 0.030 for directional nulls. |
| Ranks and intervals | Under exchangeable arm labels, check ordinal null rejection at 0.05 including rounded ties, all-failed blocks and independent failures at 1% and 10%. Require the same 0.055 upper limit for each diagnostic. On 2,000 complete panels per symmetric scenario, use 10,000 BCa draws per block. Require the 95% binomial interval for marginal coverage wholly inside [0.925, 0.975]. Count unavailable intervals separately and as noncoverage. |

For that campaign use PCG64 seed 1048 and retain scenario parameters, generated panel identifiers, independent reference code, counts and intervals. Stress arm-dependent failures and asymmetric errors separately to identify where exchangeability or the location model fails. A failed check holds the candidate for review. The small boundary fixtures establish arithmetic and refusals. Operating characteristics, power, real input eligibility and scientific benefit remain unmeasured.

## December 28 review findings

- **#2171.** In units of 1/1024, the four tiers contain four −12s, four −8s, four −8s and the pair (−7, −6). The last tier’s two delete-one Walsh medians differ, so acceleration is defined. Both evaluators return −8/1024 for the descriptive point and both BCa endpoints. Both difference slots clear Holm and the geometry readings agree. Each evaluator reports `degenerate_interval`, withholding superiority.
- **#2172.** Two copies of (0.9, 1.5, 1.7, 2.8, 3.5) Å support all five knot intervals and give rank five. Decreasing one 3.5 by 10⁻¹² Å raises the rank to six while the smallest singular value remains below the conditioning cutoff. The helper returns `rank_deficient` for the first design and `ill_conditioned` for the second. Neither yields a fit.

## Focused replay

The December 27 fixtures used baseline `39bebc4a13376f735d53c704c2f33d7d2a35eeee`. The #2169 correction uses baseline `5aaa3afc94b5daa5068a71ee70d6ebba7f0b4bbe`. The #2171 and #2172 corrections use baseline `cadb2c0312982c20548a8ce6b69a39995668ccdc`. The helper uses the Stage 4 kernels. Its tests construct every input in memory. Replay with `.venv/bin/python scripts/test_gate_a_conventions.py`. Calibration remains unrun. [Candidate helper](../../scripts/adhoc/gate_a_conventions_2026_12_27.py) · [Stage 4 kernels](../../scripts/phenix_stage4_stats.py) · [Focused tests](../../scripts/test_gate_a_conventions.py)

| Replay source | SHA-256 after #2169 | SHA-256 after #2171 and #2172 |
| --- | --- | --- |
| Candidate helper | `a1f91eb1dd66fae5db4f5f93c797df7aa502cbcc196260b9a254a8c11df655e1` | `7797d0de27c19b4b11f39eacd0751f03ba058ba8800bf215d93a13454f7a0133` |
| Fixture and checks | `23b2a3d7c588572b6b881d4957251ecb4264f6da3a5737f682cd2e088f41936d` | `378f302639a6fd29105a33fb96178a01e7acb7b9f76b50dfa6d49d0d176fe201` |
