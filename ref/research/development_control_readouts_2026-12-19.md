# Development controls and evaluator inputs, December 19, 2026

Seven of the 22 development controls retain all four Round 2 file identities.
The other 15 have a later MTZ. All 22 remain development exclusions. The
[availability record](data/development_control_readouts_2026-12-19/inventory.json)
covers 88 cache files and rechecks the six existing 1SAR identities. The
[readout record](data/development_control_readouts_2026-12-19/readouts.json)
covers the 22 controls only. It adds input evidence to
[#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) and
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
Neither issue is complete.

## Which bytes are available on M5?

The December 8 [inventory](data/phenix_development_inventory_2026-12-08/README.md)
checked the named cache on M5. This observation uses a fresh directory on M5
with copies of the exact 88 filenames from the documented M1 cache. A four-file
4M7G transfer passed before the other 21 controls were copied. All destination
digests matched their M1 sources. Compared with [Round 2](data/negative_control_round2_enrolled.json),
all 22 models, 22 deposited structural CIFs and 22 validation XML files
matched. The following groups account for every MTZ once.

| MTZ identity relative to enrollment | Count | Controls |
| --- | ---: | --- |
| Exact Round 2 bytes | 7 | 4M7G, 2VXN, 8ERE, 7TVL, 8QXQ, 9TEU, 5KXV |
| Different, matching the [Round 6 migration](data/negative_control_round6_hygiene.json) | 3 | 5XS6, 9YGW, 7OYN |
| Different, matching the [Round 7 write](data/negative_control_round7_attribution.json) | 1 | 8R5K |
| Different, matching the [Round 8 writes](data/negative_control_round8_closeout.json) | 11 | 7R2H, 7ATV, 6Q01, 6ZWY, 3ZOJ, 9P25, 6F1O, 7TWR, 6XVM, 5R32, 9TXE |

Each later write links to a Round 6 digest through its recorded pre-write
hash. The migration lacks a pre-strip whole-file hash. Its recorded observation
checks cannot establish a complete chain to the original 15 files. The
[December 12 control report](control_baseline_identities_2026-12-12.md)
used a Round 9 comparison for 2VXN. This table compares every file to Round 2.

## What the raw groups can establish

The [reader](../../scripts/adhoc/development_control_readouts_2026_12_19.py)
used Gemmi 0.7.5 on a checked snapshot of each observed MTZ. It found the
exact declared labels `FOBS`, `SIGFOBS` and `R-free-flags` with types F, Q and I.
Each triplet belongs to a single dataset within its file. Each file contains
both raw flag codes 0 and 1 and has unique integer Miller indices.
Across files, 4,123,572 of 4,594,166 raw rows have finite F and sigma.
These counts describe storage. They do not select an eligible denominator.

For each raw code, the record includes its row count, finite F/sigma count,
zero-F count and SHA-256 of signed little-endian 32-bit H, K, L triples sorted
lexicographically with multiplicity. Equal counts can hide different reflection
sets. The digest checks membership within a named MTZ and label selection.
It does not establish symmetry equivalence, source order or eligibility.
The raw groups remain unassigned. A validated free-value convention, valid
code domain, work/free/sleep ledger and shared ligand-restraint bindings
are still needed. A deposited structural CIF cannot establish those restraints.
The [original 1SAR observation](1sar_input_qualification_2026-12-08.md)
has its own declared encoding and must stay separate.

## Evaluator and selector evidence still needed

The table applies to these 22 controls under the [selected policy](phenix_step1_user_selections_2026-11-15.md).
The new sources supply input identities and raw group membership only.
The [Stage 3 checks](../../scripts/phenix_stage3_evaluators.py) validate contracts.
Each row still needs the corresponding native receipt and a parser bound to
the same subject and population.

| Channel | Units and population | Missing evidence for each control |
| --- | --- | --- |
| U06 PHENIX model_vs_data | R fractions by exact work, free and sleep HKLs | Effective settings, assigned partitions and per-channel output |
| U06 raw Gemmi | R fractions on those same HKLs | Global scaling provenance and direct-sum output |
| U06 bin-rescaled Gemmi | R fractions on those same HKLs | Bound eligible domain, source order and ties for 20 equal-count bins, work-only fit and separate output |
| U07 T01, T02, T10 | Matched heavy atoms with occupancy-primary and full alternate-conformer selections | Endpoint inventories and five-key bijections for each selection |
| U07 dual T05 | Producer-specific atoms, clashes and covalent restraints | As-output and standardized preparation receipts, separate PHENIX CDL and Gemmi dictionary bindings |
| U07 conditional T16 | DockQ score and two-sided buried area in square angstroms | Applicability, chain permutations, independently justified mapping and twice the PISA interface area |

For the [U10 selector](../../scripts/phenix_stage2_selector.py), the unit map
below follows `EXPECTED_METRIC_UNITS`. The qualified producer and parser remain
open for each metric. No control supplies the complete candidate readout
contract. The [earlier case matrix](retained_case_evaluator_qualification_2026-12-12.md)
retains the narrower historical evidence.

| Metric | Unit | What the missing receipt must identify |
| --- | --- | --- |
| `r_work` | fraction | Selected estimator and exact work HKLs |
| `llg_work` | llg_units | Work-only likelihood source and model |
| `molprobity_score` | score | Producer, version, preparation and component inputs |
| `bond_rmsz` | rmsz | Dictionary, bond population and model |
| `angle_rmsz` | rmsz | Dictionary, angle population and model |
| `clashscore` | clashes_per_1000_atoms | Hydrogen preparation and counted atom population |
| `rama_out_percent` | percent | Classified residue population and exclusions |

## Recheck

The cache stays outside Git. Use the retained M5 copy named in the inventory
or an identical local copy. The following example reads the existing files
and writes a new report. The [offline tests](../../scripts/test_development_control_readouts.py)
run without the cache. They check source joins, substitutions, code groups
and changes to membership at fixed counts.

```bash
cache="$HOME/agent-work/protstruct_review/control-qualification-20261219-evidence/control-bytes"
mkdir -p .temp
uv run --locked --extra benchmark -- python scripts/adhoc/development_control_readouts_2026_12_19.py --cache-root "$cache" --output .temp/control-recheck.json
cmp .temp/control-recheck.json ref/research/data/development_control_readouts_2026-12-19/readouts.json
uv run --locked --extra benchmark -- python scripts/test_development_control_readouts.py
```

This observation changes no exclusions, readiness flags, profiles, outcomes
or study permissions. All 22 controls belong to the original Tier 1 group.
The [development plan](phenix_development_qualification_2026-12-08.md) still
requires a decision about coverage of Tiers 2 and 4.
