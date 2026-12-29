# PHENIX development controls and freeze prerequisites

**December 26, 2026 Pacific · #1047 and #1048.** Seven retained profile dry runs and four evaluator records establish which inputs PHENIX processed and which reflections survived. The restraint warnings in 9TEU and 6LE5 can be localized to peptide chain and conformer. Their assignment to individual restraints and their scientific disposition remain open. Stage 4 still refuses a result-free freeze. These controls supply no enrollment, sleep custody or trial outcomes. [Qualification packet](phenix_development_qualification_2026-12-08.md) · [Stage 4 refusal](data/phenix_stage4_2026-11-28/freeze_refusal.json)

| Development receipt | Initial profile on the retained model | Unresolved non-hydrogen restraint lines | Native work / free losses relative to eligible input |
| --- | --- | ---: | --- |
| [9TEU · T1](data/development_evidence_2026-12-26/9TEU.json) | 226 isotropic oxygen records across 219 water residues and 1,115 anisotropic protein atom records. Retained limit 0.900013 Å. | 12 | 5 / 0 at first fit |
| [6QX0 · T2](data/development_evidence_2026-12-26/6QX0.json) | 142 water oxygen records and 3 chloride records isotropic, 1,022 protein atom records anisotropic. The separate A395/A408 water contact still needs density review. | 0 | 13 / 0 at first fit |
| [1SAR · T3](data/development_evidence_2026-12-26/1SAR.json) | START and its 2.50 Å projection. All 1,498 atoms isotropic, with 1,488 protein atoms in two TLS groups. Ten sulfate atoms are outside TLS. | 0 | 11 / 0 at extraction, all zero-amplitude work observations |
| [6LE5 · T4](data/development_evidence_2026-12-26/6LE5.json) | Four requests on one model and MTZ. Each covers 17,392 atoms with eight chain TLS groups. Both ADP settings (individual isotropic and a single group) were requested with XYZ and ADP weight optimization enabled and disabled. | 40 per request | 106 / 1 at first fit, including free index (−3, 11, 5) |

All seven runs requested five macrocycles and used dry-run mode. The separate ReadySet parameter file was parsed. Preparation, refinement and optimized weights have no execution evidence in these profiles. The initial native defaults activated occupancy refinement for 421 atoms in 9TEU and 186 in 6QX0. All four inputs lack H/D. [Profile records](native_profiles_2026-12-23.md)

## What the warnings identify

**9TEU.** Chain A has separate peptide and water blocks with the same chain identifier. All 12 warning lines are in the peptide block. Conformers A, B and C have 3, 4 and 5 reported categories respectively. For example, C reports 67 bonds, 87 angles, 31 dihedrals, 13 chiralities and 19 planarities. PHENIX counts 128 peptide residues in that conformer. In the coordinates only Lys A112 has explicit protein alt C. Its A and C records include backbone N, C and O, and its B records start at CA and include side-chain atoms. Separately, REMARK 470 names CE and NZ at Lys A25. Its blank-alt coordinates extend through CD. None of the 12 warning lines identifies Lys A25 or Lys A112. [9TEU receipt](data/development_evidence_2026-12-26/9TEU.json)

**6LE5.** Each log reports five categories for each of chains A–H, all with a blank conformer. All four logs agree on every reported value. The 160 line occurrences therefore describe **40 distinct chain-and-category summaries** on one model. The coordinates have no explicit protein alternates. The deposited unobserved-or-zero-occupancy atom table names 938 distinct author atom sites across 251 modeled residues. The per-chain residue counts are 49, 19, 20, 30, 25, 31, 55 and 22, matching each log's `truncation_to_alanine` totals. For Lys A126 the table names CG, CD, CE and NZ, and the coordinates contain N, CA, C, O and CB. Modeled MSE occurs in chains B, C, F and H. The log supplies no residue or atom keys linking its restraint counts to those annotations or to MSE. [6LE5 receipt](data/development_evidence_2026-12-26/6LE5.json)

The log numbers count native restraint entries within each category. The depositor's atom and residue counts above come directly from the coordinates and their annotations. The number of unique underlying unresolved restraints cannot be recovered from these summaries. Before either input supports a geometry comparison, the reviewer needs to decide whether the documented population is usable for that endpoint, requires a shared restraint or preparation binding, or must remain unqualified. No correction or choice is recorded here.

## Development decisions

| Requirement | Evidence now available and decision still needed |
| --- | --- |
| DQ01 · partial | The 22-control inventory found seven enrollment-identical MTZs and 15 later files. Here 9TEU uses enrollment-identical bytes with diagnostic free code 0. The 1SAR, 6QX0 and 6LE5 projections use code 1. Their parent diffraction files remain attested by the earlier receipts. Historical refinement membership and shared component dictionaries still require evidence. [Input inventory](development_control_readouts_2026-12-19.md) · [1SAR projection](1sar_input_qualification_2026-12-08.md) |
| DQ02 · coverage route chosen | 6QX0 and 6LE5 supply the selected T2/T4 development controls. Together with discrepancy controls 3G7M and 6TPW, 27 accessions are reserved. One example in each tier supports input checks. Population variance and tier-specific performance remain unqualified. [Selection and exclusions](tier_controls_2026-12-23.md) |
| DQ03 · partial | The seven initial readbacks and atom selections are byte-bound. Decide water ADP below 0.90 Å, T4 grouping and weight policy, and both factorial ADP/TLS levels. Ordinary fixed-arm ReadySet may prepare ligands. Factorial pure-H preparation disables ligand generation and requires shared frozen ligand CIFs. [Water boundary](control_crosscheck_2026-12-22.md) · [Profile alternatives](native_profiles_2026-12-23.md) |
| DQ04 · open | Select the nine Track (ii) implementation conventions covering atom/altloc scope and order, displacement, B conversion and jitter, random streams, surface/pocket eligibility, subset sampling and torsions. Deterministic development validation is pending. [DC3 register](phenix_development_qualification_2026-12-08.md#dc3--exact-track-ii-operator) |
| DQ05 · partial | U06 retains PHENIX, raw globally scaled Gemmi and separate 20-bin work-fitted Gemmi. All four starts fail exact membership before a sleep split. Preserve the eligible domain. A post-fit intersection changes the population. Bind bin order, ties and upstream fitting. U07 needs matched endpoint atoms, dual T05 preparation/dictionaries and applicable T16 mappings. U10 needs qualified work-fit and geometry readouts. [Observed HKLs](observed_reflections_2026-12-24.md) · [Readout map](development_control_readouts_2026-12-19.md#evaluator-and-selector-evidence-still-needed) |
| DQ06 · open | Select one dated provider/model snapshot across both agentic arms and all three controller roles. Bind prompts, dependencies, effective commands and budgets, then establish runtime availability. [DC5 register](phenix_development_qualification_2026-12-08.md) |
| DQ07 · open | Review restraint dispositions and chosen profiles, perturbations, parser behavior, failures and development variance before unlocking the cohort. Dry-run completion supplies no refinement effect or power estimate. |
| DQ08 · open | Select multiplicity family, missing-outcome estimand, near-tie rule, spline response/fit and T05 superiority guard. Human repeat weighting belongs to staged Gate B. [Live analysis register](phenix_development_qualification_2026-12-08.md) |
| DQ09 · open | Real 48-target intake, tier and site quotas, sequence/fold comparisons against all 27 exclusions and within cohort, starts, sites and sealed sleep derivatives remain pending. |
| DQ10 · open | The #1478 start guard replays supplied packet bytes. Real schedule, packet, seal and launch joins, isolation and key custody still need evidence. The historical Stage 4 blocker list is preserved. [Custody amendment](phenix_custody_packet_replay_2026-12-05.md) |
| DQ11 · refused | A separately reviewed admission path needs qualified development evidence, real inventory and frozen analysis under an explicit Gate A or Gate B scope. Provider selection remains null. REFMAC F3 and Attempt 05 remain held. [Stage 4 guard](../../scripts/phenix_stage4_manifest.py) |

## Offline replay and #2114 checkpoints

The M5 replay used Python 3.12.11 and source baseline `09006d97df27bfa98db340151c27a4f953f2b8e4`. The checker at commit `835644ee8f99a98366f7c6753f8a134cfd843e7f` had SHA-256 `88b49cf0ae23c204828e107f568071c402ebac3d43165bc9cdf565f33c8fb054`. It checks the published and local receipts for profile runs (`r3`), native observation runs (`r4`) and fixed-population candidate runs (`c2`), then verifies the size and SHA-256 of every listed artifact. All 84 profile, 32 observation and 20 candidate artifact instances matched. The native arrays reproduce extraction, first and returned work/free sets. Replaying the exclusions against the candidate partitions recovers the native returned sets. Candidate scores and factors are hashed as opaque bytes. [Offline checker](../../scripts/adhoc/development_evidence_2026_12_26.py) · [Focused tests](../../scripts/test_development_evidence.py)

For #2184 the checker rejects a second peptide block for the same chain and conformer, even when the two blocks report different warning categories. The revised checker has SHA-256 `5ab24a38fa6d99d4150afd9f4eae8c3db7fbe8fe4643adba8ac9656c59f40305`. Offline replay reproduced all four December 26 receipts byte for byte.

```bash
py=.venv/bin/python
checker=scripts/adhoc/development_evidence_2026_12_26.py
base="$HOME/agent-work/protstruct_review"
roots=(--profiles "$base/native-profiles-20261223-evidence"
       --observations "$base/observations-20261224-evidence")

"$py" "$checker"  # dry plan
"$py" "$checker" --case 9TEU "${roots[@]}" --check || exit 1
for id in 6QX0 1SAR 6LE5
do
    "$py" "$checker" --case "$id" "${roots[@]}" --check || exit 1
done
"$py" scripts/test_development_evidence.py
```

The first end-to-end control produced only `9TEU.json`. Its verified SHA-256 was `89e9c76746c7bb34a46110454cf61137b495a19cec83131a9610fa6cda93ac91` before the other controls used the same path. For first-time production, `--write` creates a new per-control receipt and refuses an existing destination. Use `--check` on the retained set. The four full output pins are in the focused tests.

For #2114, compare the model, MTZ, receipt and log digests first. Replay the 9TEU conformer split, 6LE5 repeated chain totals, 1SAR extraction losses and 6LE5 free-index loss. The historical candidate fitted work alone and scored every eligible work and free index. Its estimator would need a separate scientific decision before registration. Independent factor/mask validation and the sensitivity of the near-boundary 1SAR solvent B parameter remain open. The installed executable and module digests are source-attested here. The replay covered retained M5 bytes only. The Stage 4 guard reproduced the complete pinned refusal. [Candidate validation limits](fixed_population_2026-12-25.md#what-the-checks-establish) · [Stage 4 refusal](data/phenix_stage4_2026-11-28/freeze_refusal.json)

Review #2151 clarified which switches varied. The [group-on](data/native_profiles_2026-12-23/6LE5-group-on.json) and [group-off](data/native_profiles_2026-12-23/6LE5-group-off.json) readbacks show both optimization flags and the force flag changing together. The dry runs stopped before optimization.

Review #2155 distinguished selected atom records from residues. The 9TEU PDB identified by the [profile receipt](data/native_profiles_2026-12-23/9TEU-fixed.json) gives 219 water molecules in its FORMUL record. Counting HOH chain, residue number and insertion code gives the same total. HOH A290 contributes three oxygen records with alternate locations A, B and C and occupancies 0.25, 0.25 and 0.50.

Review #2159 narrowed the warning column to the unresolved restraint messages. The [6QX0 receipt](data/native_profiles_2026-12-23/6QX0-fixed.json) separately records the 0.391 Å water contact. A zero in that column leaves other warning types open.
