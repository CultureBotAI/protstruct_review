# Which control inputs change the assessment?

On December 22, 2026, we checked the files for the 22 development controls
against the [population ledger](control_population_ledger_2026-12-20.md).
Two choices affect the proposed comparisons. Using the spacing of retained
reflections in place of the enrollment resolution changes which water
treatment needs testing for two controls. Using mmCIF occupancies in place
of PDB occupancies changes the primary conformer for nine atoms in 9YGW.

The [per-control record](data/control_crosscheck_2026-12-22.json) supports
input qualification for [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047)
and [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
All controls remain excluded from the prospective study. This audit uses
existing input files and the [November 15 selections](phenix_step1_user_selections_2026-11-15.md).
It estimates no change in model quality.

## Resolution and water treatment

All 22 controls remain in Tier 1 under either resolution definition.
The same 11 versus 11 split at 0.90 Å conceals two changes in membership.
U04 specifies isotropic water at and above that boundary within this tier.
Below it, the isotropic and anisotropic alternatives still require a
development comparison.

| Control | Enrollment (Å) | Minimum retained spacing (Å) | One limiting H, K, L | Water heavy atoms | If using retained spacing |
| --- | ---: | ---: | --- | ---: | --- |
| 5XS6 | 0.87 | 0.902339 | 112, 0, 0 | 823 | Isotropic |
| 5R32 | 0.90 | 0.899523 | −5, 46, 47 | 358 | Compare both alternatives |

The 5XS6 MTZ matches the [Round 6 migration record](data/negative_control_round6_hygiene.json).
That migration dropped no columns for 5XS6. The [Round 5 notes](../../data/agents/round5/5XS6/decisions.md)
already report 0.902 Å and 570,428 observations. The 5R32 file matches
the [Round 8 write](data/negative_control_round8_closeout.json).
These observations cannot attribute either difference to a particular step. For 5R32, rounding to two decimals hides the
boundary crossing. Keep both enrollment and observed values and identify the
actual reflection selection and effective resolution in the native run
before assigning either treatment. Keep all water conformers in the input
inventory. Reducing it to the 8,571 primary water positions would omit part
of the 8,838 records that a parameter selection must account for.

The [reader](../../scripts/adhoc/control_crosscheck_2026_12_22.py) decodes the
little-endian MTZ table directly. Rows with finite F and finite positive
sigma enter the eligibility check. If any eligible F is zero or negative
in either the file or the ledger, the reader stops the audit because the
current comparison covers positive amplitudes only. All eligible F values
in these 22 inputs were positive. We compared the exact sorted
H, K, L membership per raw code with the earlier Gemmi census. For each of
the 4,123,570 retained rows we derived the spacing from the reciprocal
metric of the header cell and checked it against Gemmi's spacing at the
same row. The relative numerical tolerance was one part per million.
The reader requires a merged file with missing values encoded as NaN,
matching global and dataset cells and the recorded column identities.
The record gives the cell lengths in Å, angles in degrees and the number
of spacings tied with the minimum within a relative tolerance of 10⁻¹².
For ties we report the lexicographically first H, K, L. The minimum
describes those input rows only. Native evaluators can exclude
additional rows.

## What each flag code can establish

The two observed codes allow two hypothetical choices of a single free
value. For each, we applied only the minimum counts and inclusive
free-fraction bounds from [U01](../../scripts/phenix_stage3_intake.py).
Eight controls miss those requirements under both choices, namely 7ATV,
3ZOJ, 9YGW, 9P25, 8QXQ, 5R32, 7OYN and 9TXE. This is a diagnostic use
of prospective criteria on historical development controls. It does
not change their membership. For the remaining controls the counts
cannot establish which reflections were actually withheld.

The evidence retains the original row order by hashing the sequence of
signed little-endian int32 H, K, L triples for the complete subset and
each raw code. A producer comparison still needs a source for the flag
convention, a work/free/sleep assignment, matching HKLs and a separate
record of fitting and exclusions for each evaluator. Preserve the original
flags. Relabeling or resampling them to meet the count requirements would
change the comparison.

## Atom populations and alternate conformers

The direct PDB reader and the deposited structural mmCIF agree on all
57,397 heavy-atom identities and elements. The CIF supplies entity
membership. A chain's modified residues can have HETATM records, so
record type alone cannot define the macromolecular population.

| Entity | All heavy records | Resolved primary positions using PDB occupancy |
| --- | ---: | ---: |
| Polymer | 48,048 | 44,377 |
| Water | 8,838 | 8,571 |
| Non-polymer | 511 | 471 |
| Total | 57,397 | 53,419 |

The totals describe the independent file comparison across all 22 models.
U07 selects the highest occupancy separately for each atom and breaks a
tie in favor of A only when A is among the maxima. The remaining records
comprise 3,960 secondary conformers and 18 records with unresolved ties.
The full identity includes model number, author chain, residue number,
insertion code, residue name, atom name and alternate label. Each membership
hash covers the sorted keys serialized as compact ASCII JSON arrays.
For restraint review, check both non-polymer components and modified
polymer residues. The PDB files contain 37 heavy-atom HETATM records
in the polymer entities, comprising 7 CSS records in 6ZWY, 14 CSO in
9YGW and 16 65T in 7OYN. This accounts for the difference between
548 non-water HETATM records and 511 non-polymer records. The structural
CIF supplies no shared restraint binding.

The [Stage 3 reader](../../scripts/phenix_stage3_evaluators.py) checked the
PDB bytes separately. Sixteen models yielded complete matching primary
selections. The diagnostic call retains unresolved groups so the following
limitations remain visible.

* Five inputs repeat a chain identifier after an intervening chain.
  Stage 3 refused 6Q01, 9YGW, 7TWR, 6XVM and 7OYN. Their direct counts
  above cannot be used as accepted Stage 3 projections. Preserve the
  original segmentation until a separately verified mapping accounts
  for each record and its chain context.
* 3ZOJ matched the diagnostic projection with eight unresolved atom
  positions in Arg 195 of chain A (B and C). The direct reader also found
  an unresolved water oxygen in 6Q01 chain B, residue 241 (C and D).
  6Q01 also belongs to the five refusals. Neither tie includes A.
* Occupancy values differ for 2,555 records across five models. Only
  9YGW changes the primary selection. For nine atoms in Glu 90 of chain A,
  PDB occupancies of 0.50 and 0.50 select A. The deposited mmCIF records
  0.496 and 0.504, selecting B. Retain the format and exact parent digest
  for each comparison. Do not silently substitute the CIF selection into
  a PDB-based assessment.

## Decisions before a comparative run

Use the [qualification plan](phenix_development_qualification_2026-12-08.md)
to keep the following decisions separate.

1. The retained controls cover Tier 1 and [1SAR](1sar_input_qualification_2026-12-08.md)
   supplies a Tier 3 case. On December 23 the owner chose separate
   development controls for Tiers 2 and 4. Extend the exclusions to
   cover those controls before accessing any held-out inputs.
   Limit empirical input claims to the observed cases.
2. Resolve the water boundary and the atom and restraint mappings above
   before freezing target-specific selections. Verify the native effective
   parameters on a single eligible development input before scaling up.
3. Retain the separate default-pipeline and agent arms, the later blinded
   human comparison and the predeclared endpoints. Paired R-free needs
   independent scoring on matched reflections. Site claims require both
   experimental density and coordination evidence. The present checks
   cannot support either endpoint or authorize a study freeze.

## Reproduction

Use the [December 19 cache](development_control_readouts_2026-12-19.md).
The reader checks the recorded hashes for the PDB, structural CIF and MTZ
for each control. The output paths must be new. Inspect the single 9YGW
result for the chain refusal, nine changed positions and 269,217 retained
reflections before running all controls. Floating point spacings may vary
in their last digits across platforms.

```bash
cache="$HOME/agent-work/protstruct_review/control-qualification-20261219-evidence/control-bytes"
reader=scripts/adhoc/control_crosscheck_2026_12_22.py
mkdir -p .temp
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --plan
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --case 9YGW --output .temp/check-9ygw.json
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --output .temp/control-crosscheck.json \
    --compare ref/research/data/control_crosscheck_2026-12-22.json
uv run --locked --extra benchmark -- python scripts/test_control_crosscheck.py
```

The comparison checks the new file against the archived result. Only
the minimum spacing (relative tolerance 10⁻¹²) and the maximum relative
spacing error (absolute tolerance 10⁻¹²) may differ. All memberships,
counts, digests and other fields must match exactly.

The [offline tests](../../scripts/test_control_crosscheck.py) check the
saved identities and population arithmetic and exercise controlled PDB,
CIF and MTZ examples. Repeating the actual input comparison requires the
pinned external files.
