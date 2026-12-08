# Retained original 1SAR input qualification — 2026-12-08

**Status: one actual retained-input replay completed.** The fresh
[qualification receipt](data/1sar_input_qualification_2026-12-08/qualification.json)
records equality of the complete original/projection selected-row maps and the full
fresh/historical projected-ledger join (`complete_raw_maps_equal` and
`historical_projected_ledger.complete_fresh_projected_ledger_equal`). This is the bounded
input-binding leaf in [issue #1943](https://github.com/CultureBotAI/protstruct_review/issues/1943).
It supplies no refinement result or readiness decision. Independent result review,
the full required repository gate and published CI remain pending at this note's update.

The existing [development qualification packet at PR #1939 head
`51dd7a1e17deb8f6603b5148adf3d8da1ac64636`](https://github.com/CultureBotAI/protstruct_review/blob/51dd7a1e17deb8f6603b5148adf3d8da1ac64636/ref/research/phenix_development_qualification_2026-12-08.md)
remains the source for the wider DQ01–DQ12/DC1–DC7 prerequisites. This leaf implements the
already source-declared 1SAR observation labels and free-mask encoding in the
[November 6 preregistration](1sar_rerun_2026_11_06_preregistration.md). It adds an input
binding receipt; it does not change that registration, the availability-only inventory,
the scientific policy, or earlier evidence.

## Exact inputs and separate roles

Let `A` denote
`data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt04/inputs/`.
Paths in the generated receipt are repository-relative. Historical absolute staging paths
are not reopened or used as current locations. The table records
`artifact_identities[role].path` and `.sha256`; the archive member is recorded separately
in `archive_member.name` and `.sha256`.

| Role / `artifact_identities` key | Retained source | SHA-256 |
|---|---|---|
| Original archive / `archive` | `data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip`, member `data/1sar.mtz` | `9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054` (archive) |
| Original input / `original` | `A/original_data.mtz` | `f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2` |
| Second original copy / `retained_original_copy` | `data/coscientists/openscientist/retained_evidence_2026-09-23/data/1sar.mtz` | `f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2` |
| Observation-only projection / `projection` | `A/projected_observations.mtz` | `6edbe54b2ec7b815f30b6bd20a7264a7c978721189670e39e20d876d9b4fece7` |
| Historical admission relationship / `admission` | `A/input_admission.json` | `ae4e00feac09a2f2aece9c9789f78cca1ce508e7bffd2f255c7bf4efb9bb06a6` |
| Historical **projected** HKL ledger / `projected_ledger` | `A/input_hkl_ledger.json` | `35543c5821665de8f65b5fbd153669556dfef766ac8b156dc001a0c5b667a51e` |

The original input has 16 columns and the projection has six
(`original_observation.layout.ncols`, `projection_observation.layout.ncols`). The historical
ledger's `historical_projected_ledger.mtz_sha256` binds the projection. Its admission belongs
to retained R4 Attempt04 (`historical_admission_subject` and the source path above); that
historical subject identity is preserved without making a new model assessment.
Original-input observations and fresh projected observations occupy separate receipt
fields. Additional original filtered/calculated columns never become selected observations
(`original_observation.layout.columns` and `.selected_bindings`).

## Observed input populations and joins

The following values were freshly derived from the original bytes. Field names below
are under `original_observation.counts`; `projection_observation.counts` agrees. The
historical admission counts are a cross-check, not sufficient acceptance evidence.

| Scope | Observed rows | Receipt field |
|---|---:|---|
| All raw input | 7,248 | `raw_total` |
| Raw work / free / unassigned | 6,505 / 723 / 20 | `raw_work` / `raw_free` / `raw_unassigned` |
| Eligible input | 7,228 | `eligible_total` |
| Eligible work / free | 6,505 / 723 | `eligible_work` / `eligible_free` |
| Eligible zero-F / negative-F | 11 / 0 | `eligible_zero_f` / `eligible_negative_f` |
| Excluded total / nonfinite F | 20 / 20 | `ineligible_total` / `ineligible_nonfinite_f` |
| Additional nonpositive or nonfinite SIGF exclusions | 0 | `ineligible_nonpositive_or_nonfinite_sigf` |
| Excluded with an unassigned flag | 20 | `ineligible_unassigned_flag` |

Eligibility tests F before SIGF, so the zero SIGF-category count does not assert that all
raw SIGF values are finite and positive. The finite flag domain is `[0,1]`
(`original_observation.observed_finite_flag_values` and the corresponding projection
field); `declared_encoding` specifies work 0 and free 1. Unassigned flags remain separate.
The complete `partitions.raw_unassigned` and `partitions.excluded_nonfinite_f` populations
share count 20 and HKL digest
`23d4ccc46adf0ad0956e663169aa633f8bab376d2ce03deb1a5d3c2029bebaf9`
under both observation objects, preserving the excluded padding population.

Both observation objects record canonical raw-map SHA-256
`b6042ad236ce5062399a45d57946764707ff08c11b079a21046d027405d70c85`
in `canonical_raw_map_sha256` and source-order SHA-256
`59e4103f985a6c3d226fc4e38eda74d5cedd976c5e7f0bdc5bfb4818bc69818d`
in `source_order_raw_rows_sha256`. The selected raw rows agree both by canonical HKL map
and in source order, while the MTZ byte identities above remain distinct. The complete
fresh projected ledger matches the retained projected ledger
(`historical_projected_ledger.complete_fresh_projected_ledger_equal: true`).
`retention_audit.audit_status` is `preserved`; its `missing_input_hkls`,
`invalidated_input_hkls`, `new_usable_output_hkls`, `changed_observations` and
`changed_flags` lists are empty. Counts alone did not establish these joins.

## Bounded method

The [dated helper](../../scripts/adhoc/onesar_input_qualification_2026_12_08.py) joins
`onesar_rerun.read_verified_archive_member`, `_inspect_mtz_layout`,
`build_input_hkl_ledger`, and `t03_reflection_retention.audit_mtz_retention`. It contains no
additional MTZ parser. The CLI supports only these fixed artifacts and a fresh output
path. Its pure `qualify_pair` function accepts byte strings and external expected hashes
so owned synthetic fixtures can exercise the same acceptance logic.

The fixed file route verifies archive/member identity, equality of both retained original
copies, all four original/projection/admission/ledger pins, and the pinned reader and
preregistration files. The declared selected columns are `F-obs/F`, `SIGF-obs/Q`, and
`R-free-flags/I`, each observed in dataset 1 in both `layout.selected_bindings` fields.
The reader validates little-endian IEEE merged MTZ
layout, `VALM NAN`, zero batches, unique column identities, unique integral HKLs, and
crystallographic/indexing context. Work is explicitly 0 and free is explicitly 1 within
the declared `{0,1}` domain; no class-frequency inference occurs.

Eligibility follows the existing reader: finite F, including zero and negative F, and
finite positive SIGF. Every eligible row requires a valid integral declared flag and the
eligible work/free sets must both be nonempty. Nonfinite F and nonpositive/nonfinite
SIGF exclusions remain separately counted and retain their raw rows and selected words.
Unassigned padding is retained. The helper compares the complete original and projected
raw maps, then compares the complete fresh projected ledger with every collection and
field of the retained projected ledger. Admission hashes, encoding, dimensions, context,
retention audit and ledger counts must agree. No projection is generated.

The compact receipt avoids duplicating the large historical ledger. Digest serialization
is explicitly included in the receipt's `serialization` object:

- Canonical JSON uses Python `json.dumps(sort_keys=True, separators=(',', ':'),
  ensure_ascii=True, allow_nan=False)`, encoded as ASCII with no trailing newline.
  Digests are lowercase hexadecimal SHA-256 values.
- The complete canonical raw map is the ledger's `raw_rows`, sorted by the numeric
  `(h,k,l)` tuple, removing only `row_index`. Every other field, including eligibility,
  partition, decoded value and each exact selected binary32 word, remains in the digest.
- Word hex is the eight-digit hexadecimal representation of the little-endian uint32
  interpretation of the four-byte word. Nonfinite decoded values may be null; their
  word hex still retains signs and NaN payloads.
- Each partition digest covers the complete numerically sorted list of `[h,k,l]`
  triples in that population. Raw work/free/unassigned, eligible work/free,
  exclusion reasons, and eligible zero/negative F are identified separately.
- The source-order digest covers the complete `raw_rows` list **including** `row_index`.
  It and the MTZ byte digest are separate from the canonical HKL-map digest; a row
  permutation is not falsely described as byte identity.

The fixed route checks named input/source hashes before and after reading and records
the helper's own on-disk hash. Reader baseline
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` names the retained source basis
(`reader_baseline_commit`). `before_after_file_hashes_equal` is true. These are file
snapshots, with the limits stated in `source_identity_limit`, not loaded-code, dependency,
process or runtime attestation. The operation
does not launch PHENIX, CCP4, network or provider calls, or generate EVAL/QDS records.
Output uses exclusive file creation: an existing path is refused, and a failed partial
write is preserved for inspection rather than removed or overwritten.

## Receipt and validation status

The [focused suite](../../scripts/test_onesar_input_qualification.py) uses owned synthetic
16-column and six-column MTZs built with the existing test builder. It covers complete
positive membership and count assertions; byte/order/map distinctions; coherent foreign
input pins; malformed eligible flags; zero/negative F; each SIGF exclusion class; altered
padding words for all three selected columns; changed HKLs, observations and masks;
contradictory historical projected-ledger identity/partitions; ambiguous inputs/JSON;
and exclusive output creation. Native and projection-writing transport hooks are
tripwires; core parsing and acceptance remain real.

PRIMARY completed the actual replay on 2026-12-08 from 11:34:49Z to 11:34:50Z. The
[receipt](data/1sar_input_qualification_2026-12-08/qualification.json) is 13,717 bytes with
SHA-256 `ad88fbae84d0a07288b64d98c8721a2d53ed7a3918adc290f1bd59127ee1dab2`.
Exit status was 0 with empty stdout/stderr; PRIMARY also inspected the result fields.
These operational facts are recorded in Report8337 and its saved invocation, time, exit,
stream, checksum and field-check evidence. The [result README](data/1sar_input_qualification_2026-12-08/README.md)
identifies those exact sources and gives fresh-path reproduction commands.

The source review in Report8336 found no confirmed findings. PRIMARY's focused suite
passed all 11 synthetic tests and Ruff passed; `focused-8335.log/.exit` and
`ruff-8335.log/.exit` are the retained evidence identified in the README. Independent
actual-result review, the full required repository gate and published CI remain pending
at this update. This documentation edit performs no replay or validation execution.

## Boundaries that remain

This input leaf cannot complete DQ01 or establish study readiness. Exact shared ligand
restraint bytes and model-component coverage remain unresolved; a coordinate mmCIF or
an empty shared-CIF list does not supply that binding. Common H/D-free model evidence,
pure-H profile/PHIL compatibility, target tool/runtime bindings, perturbation/readout/
controller/analysis decisions, and native qualification remain separate work.

The fixed-head qualification packet cited above records 22 historical controls and 88
documented missing cache paths; these remain scoped availability findings. This leaf
neither searches those paths nor promotes their arrays
to observed inputs. The Tier 2/4 scope decision remains open; retained original 1SAR MTZ
context remains Tier 3 and is distinct from its deposited reference. Real input custody,
enrollment, freeze and the staged human Gate B are still required where applicable.

All development/enrollment/freeze/execution/outcome flags remain false, provider selection
remains null, and outcomes/criterion bindings remain empty. 1SAR remains a development
exclusion; SAR1–SAR6 methods and the REFMAC follow-up remain distinct from U01–U14.
REFMAC F3/Attempt05 remain held. Input parsing supplies no comparative-benefit, power,
held-out-performance or evaluator-agreement result.
