# Which control populations can we verify?

The [input ledger](data/control_population_ledger_2026-12-20.json) adds a
coordinate census and a reflection audit for all 22 Tier 1 development
controls. It advances [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047)
and [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
The [December 19 inventory](development_control_readouts_2026-12-19.md)
remains the authority for the four source files per control. Seven controls
match the enrollment MTZ. The other 15 use later bytes, three from Round 6,
one from Round 7 and eleven from Round 8. Each observation names its exact
model and MTZ. All controls remain excluded from the prospective cohort.

## Coordinate evidence for profile decisions

Every model has a nonblank alternate-location field. A comparison therefore
needs both the primary conformer assignment and the full conformer audit
in [U07](phenix_step1_user_selections_2026-11-15.md). The ledger counts
each deposited record once. It makes no occupancy choice.

| PDB record population | Records | With a matching ANISOU |
| --- | ---: | ---: |
| Non-water ATOM, excluding H and D | 48,011 | 47,966 |
| Water heavy atoms | 8,838 | 7,088 |
| Other HETATM, excluding H and D | 548 | 534 |
| H or D across all records | 27,763 | 2,151 |

Eleven controls fall below 0.90 Å by enrollment resolution. The others
include the boundary itself. In the first group, 4M7G has matching ANISOU
records for all 353 water heavy atoms. 7R2H has none for its 335. Deposited
practice alone cannot settle the sub-0.90 Å water choice in U04. The routing
field uses enrollment resolution, which may differ from the usable range of
a later MTZ. For example, the [5XS6 history](../../data/agents/round5/5XS6/decisions.md)
requires a separate range check. The per-model list of other HETATM residue
names identifies components to review for restraint coverage. It includes
ions and modified residues. It confers no ligand or polymer classification.

## Reflection evidence for the reciprocal comparison

| Disjoint raw groups across 22 files | Rows |
| --- | ---: |
| Nonfinite amplitude or uncertainty | 470,594 |
| Both finite, uncertainty at most zero | 2 |
| Both finite, positive uncertainty and nonpositive amplitude | 0 |
| Both finite and positive | 4,123,570 |
| All rows | 4,594,166 |

The two finite exceptions are in 8QXQ, raw code 1. A finite-only filter
would retain both. The ledger separates these cases before assigning roles.
It records counts and membership hashes for each bucket within each raw
code. Code frequency cannot prove which observations were held out.

For U06, compare the exact participating HKLs for each producer with the
role ledger once the flag convention, exclusions and sleep assignment have
independent support. Record any differences before comparing PHENIX, the
work-fitted Gemmi estimate and the direct-sum companion. For U07, the raw
atom census precedes hydrogen preparation, dictionary matching and
cross-tool atom mapping. The U10 selector still needs work-only likelihood
and fit inputs and qualified geometry readouts. The
[metric map](development_control_readouts_2026-12-19.md) lists their units.

## Reproduction and limits

The [reader](../../scripts/adhoc/control_population_ledger_2026_12_20.py) rechecks the 88 file digests
and reproduces the raw group memberships. It uses PDB columns 7–27 for
fixed-width identity, columns 77–78 for element and HOH, WAT or DOD for
water. The coordinate digest covers sorted 21-byte keys. Each reflection
digest covers sorted signed little-endian int32 H, K, L triples. These
digests test membership at the declared granularity. The file digests bind
all remaining fields. [Offline tests](../../scripts/test_control_population_ledger.py) verify conservation,
substitution refusal, disjoint buckets and changed membership at fixed counts.

```bash
cache="$HOME/agent-work/protstruct_review/control-qualification-20261219-evidence/control-bytes"
mkdir -p .temp
reader=scripts/adhoc/control_population_ledger_2026_12_20.py
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --plan
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --case 4M7G --output .temp/one.json
uv run --locked --extra benchmark -- python "$reader" --cache "$cache" --output .temp/control-populations.json
cmp .temp/control-populations.json ref/research/data/control_population_ledger_2026-12-20.json
```

The first case reproduced 234,158 rows and matched the full run. No
refinement or study outcome was generated. Both issues remain open for
restraint and profile decisions, validated partitions, matched evaluator
readouts and wider tier coverage. The [qualification plan](phenix_development_qualification_2026-12-08.md)
keeps 1SAR separate and specifies the prerequisites for a study freeze.
