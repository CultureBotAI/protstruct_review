# Separate development controls for Tiers 2 and 4

On December 23, 2026 the owner selected the additional-control route in
[DC1](phenix_development_qualification_2026-12-08.md#dc1--development-tier-coverage)
for [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) and
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
The new development inputs are **6QX0 in Tier 2** and **6LE5 in Tier 4**.
The original controls supply Tier 1 and the retained 1SAR input supplies Tier 3.
One example per missing tier gives us a way to test input handling. It cannot
establish the performance of a resolution-specific refinement protocol.

## Selection and exclusions

We looked for single-dataset X-ray examples with available coordinates,
observed amplitudes, uncertainties and deposited free flags. We used a
small lysozyme structure for Tier 2 and searched the historical
[Round 38](data/round38_xray_selection.json) and
[Round 41](data/round41_xray_selection.json) input lists for Tier 4.
Selection used the tier, input availability, completeness and agreement
of the free counts. We did not compare refinement outcomes to choose a
control. This is a convenience sample for development.

Two Tier 4 candidates had conflicting free counts. We retained those as
discrepancy controls. The table gives the header count from the coordinate
file, then the independent count of rows labelled `f` in the archived
diffraction file. Each accession links to the depositor record. Each
receipt includes the original file digests.

| Accession | Tier | Reported refinement limit (Å) | Header free | File free | File observed (`o`) | Omitted (`x`) | Receipt |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [6QX0](https://www.rcsb.org/structure/6QX0) | 2 | 1.35 | 1,206 | 1,206 | 23,094 | 1,921 | [Development](data/tier_controls_2026-12-23/6QX0.json) |
| [6LE5](https://www.rcsb.org/structure/6LE5) | 4 | 3.10 | 2,802 | 2,802 | 54,709 | 29 | [Development](data/tier_controls_2026-12-23/6LE5.json) |
| [3G7M](https://www.rcsb.org/structure/3G7M) | 4 | 2.91 | 819 | 318 | 3,934 | 25 | [Discrepancy](data/tier_controls_2026-12-23/3G7M.json) |
| [6TPW](https://www.rcsb.org/structure/6TPW) | 4 | 2.90 | 751 | 766 | 14,520 | 26 | [Discrepancy](data/tier_controls_2026-12-23/6TPW.json) |

All four inspected accessions are reserved. [Intake](../../scripts/phenix_stage3_intake.py)
and [deduplication](../../scripts/phenix_stage3_dedup.py) reject them by
accession, delimited target identifier and the registered file hashes
where an artifact is supplied. Together with the original 23 exclusions
this protects 27 accessions. The historical 23-entry manifest and synthetic
pair plan keep their original scope. Exact identifiers and file digests
cannot detect a renamed, re-encoded relative. Before any prospective
enrollment, the real pair plan must cover all 27 with the
[U02 sequence and fold screens](phenix_step1_user_selections_2026-11-15.md).
The new examples must never enter the held-out analysis.

## What the files establish

The [preparation script](../../scripts/adhoc/tier_controls_2026_12_23.py)
checks both source digests and crystal settings. It reads
[reflection status](https://mmcif.wwpdb.org/dictionaries/mmcif_pdbx_v50.dic/Items/_refln.status.html)
and requires the deposited integer flag to separate the free and observed
groups wherever that column exists. The original files use code 0 for
the free rows in all three cases with numeric flags. The local measured-only
MTZ uses **1 for free and 0 for work**. The script writes this encoding
from status and checks the complete ordered index sequence, every
amplitude and uncertainty at MTZ precision, and the exact free indices
after conversion through the Stage 3 reader. It drops calculated columns.
The work counts precede any sleep partition. The free-set hash uses sorted
H, K, L lists in compact ASCII JSON.

For 3G7M the recorded statuses lack a companion numeric flag column and
conflict with the reported count. The script retains the counts only.
For 6TPW the numeric flags agree with the statuses. Its projection is
useful for diagnosing the count discrepancy. Keep it out of profile
selection. No flag was regenerated to reproduce either header.

For the two selected examples, count agreement cannot prove which indices
the original refinement used. The deposited structural CIFs still require
verified atom mappings and any necessary shared restraints. Next, compare
the native effective parameters with U04 on each qualified development
input, including ordered solvent for Tier 2 and its omission in Tier 4.
Tier 4 ADP/TLS and weight choices remain open. Profile tests, matched
evaluator comparisons and the later human arm each need separate evidence.
These inputs grant no study execution or enrollment authority.

## Reproduction

The original files are public RCSB deposits. Keep them and any generated MTZ
files in a private cache outside Git. Run the commands below from a fresh
checkout with the locked benchmark environment. The first source command
prints the plan. The download writes two source files and acquisition
metadata. The preparation script checks the pinned hashes before processing
and requires a fresh output directory. If RCSB revises a deposit, use the
pinned originals for replay.

```bash
cache="$HOME/agent-work/protstruct_review/tier-inputs"
mkdir -p "$cache"
id=6QX0
fetch=scripts/adhoc/tier_source_2026_12_23.py
prepare=scripts/adhoc/tier_controls_2026_12_23.py
uv run --locked --extra benchmark -- python "$fetch" --cache "$cache" --case "$id"
uv run --locked --extra benchmark -- python "$fetch" --cache "$cache" --case "$id" --fetch
uv run --locked --extra benchmark -- python "$prepare" --cache "$cache" --case "$id" --output "$cache/$id"
cmp "$cache/$id/input.json" "ref/research/data/tier_controls_2026-12-23/$id.json"
uv run --locked --extra benchmark -- python scripts/test_tier_controls.py
```

Verify the 6QX0 projection and receipt before repeating for 6LE5, 3G7M
and 6TPW. The [offline tests](../../scripts/test_tier_controls.py)
check the saved receipts, exclusion behavior and synthetic status conflicts.
They do not download the deposits.
