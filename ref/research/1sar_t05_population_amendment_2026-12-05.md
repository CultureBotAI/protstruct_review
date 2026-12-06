# 1SAR geometry populations and denominators — prospective clarification

Date: 2026-12-05. Related issue: [#1006](https://github.com/CultureBotAI/protstruct_review/issues/1006).

This amendment implements the population-evidence requirement in
`1sar_rerun_2026_11_06_preregistration.md` §3, T05 row, without changing that
registration or a historical result. It adds an offline contract and owned
synthetic tests. No Reduce, Probe, PHENIX or other scientific executable ran to
produce this amendment. It supplies no newly observed native selected population,
cross-tool calibration, scientific admission or study outcome.

## The two historical definitions remain separate

| Item | Standalone legacy helper | PHENIX clashscore route inspected |
|---|---|---|
| Contact selection | Exact selectors `ogt33 not water` and `ogt33`. | The original model hierarchy supplies maximum occupancy before the prepared hydrogen-bearing string is passed to Probe. The source uses the smaller of that maximum and 10, formatted as an integer selector; maximum occupancy 1.0 gives the source-predicted `ogt1 not water` / `ogt1`. Actual execution argv still require retention. |
| Denominator | All PDB `ATOM`/`HETATM` records except literal residue name `HOH`; no occupancy filter. | Probe-selected count from a separate `-dumpatominfo` operation using the source selector. A scalar count does not establish selected-key membership. |
| Numerator | Unique unordered `bo`/`wo` raw atom-label pairs whose field 5 (`min_gap`) is at most −0.4 Å. The helper does not subtract H-bond pairs. | The inspected non-fast, non-condensed path groups adjacent identical directed atom labels, retains the first type and minimum field 6 (`gap`), then counts unordered `bo` pairs at gap at most −0.4 Å after excluding pairs also classified `hb`. |
| Hydrogen preparation | Dictionary-explicit `reduce -build` electron-cloud branch; preparation and dictionary identities remain required. | The wrapper's preparation/hydrogen/flip settings must be retained separately. Matching a nominal convention or hydrogen coordinates does not match selection or numerator definitions. |

Committed helper anchors are `scripts/bench_t05_clashscore_h.py:69–79,111–112,138–168`
and its independent legacy replay in
`scripts/bench_dictionary_loaded_reduce.py::recount_legacy_ec`.
The inspected vendor source is
`PHENIX_PREFIX/lib/python3.9/site-packages/mmtbx/validation/clashscore.py`, SHA-256
`d7d3e75109ec826b79d182bef8c2a8cae64f2c9b34d9f71bc600af21f30eb1fa`:
original-hierarchy maximum occupancy at lines 180–187; selector construction at
395–424; raw gap parsing at 345–358; contact grouping/filtering at 434–495;
denominator calculation at 575–600. These are source observations, not evidence
that a later invocation used those options or that an installed binary shares
all source semantics. The new contract supports this narrow uncondensed route;
it refuses additional option layouts instead of silently interpreting them.

The difference is relevant to the retained starting input. In archive
`data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip`
(SHA-256 `9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054`),
member `data/1sar.pdb` has SHA-256
`6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4`.
Its line 1307 records CYS B72 SG occupancy 0.30. The inspected Probe stores parsed
occupancy as C float (`readPDBrecs.c:212–214`, `abin.h:57`, `probe.c:2642`), then
compares the promoted binary32 value with the double expression selector integer
divided by 100 (`select.c:669–670`). The offline prediction preserves that storage
rounding: decimal 0.33 rounds slightly upward and passes `ogt33`; exactly
representable 0.50 fails strict `ogt50`. B72 SG remains below the `ogt33` boundary
and passes the `ogt1` predicate. These are source arithmetic predictions, not a
claim that a native selected-key ledger was observed.
The focused archive test verifies the identities and this distinction directly.

## What the prospective contract retains

`scripts/onesar_t05_population.py::build_population_record` receives actual
original/prepared PDB bytes, raw contact bytes and (where supplied) count-output
bytes. It binds exact contact/count argv and the actual bytes of the named
producer source, Probe source/executable, preparation executable and dictionary.
Portable source labels accompany their SHA-256 and byte length. Preparation argv,
hydrogen regime and flip policy remain explicit declarations; their hashes do
not prove that preparation ran.

The contract keeps the contact source and target selections, numerator pairs and
denominator population distinct. Its atom keys retain model, chain, residue
number, insertion code, residue name, atom name and altloc. It rejects duplicate
or ambiguous identities and unsupported layouts. Hydrogen and deuterium atoms,
low occupancies and alternate atoms are not silently removed from the legacy
denominator. Only literal `HOH` is excluded by that historical rule; this is not a
reimplementation of Probe's native water classifier. The occupancy prediction
likewise makes no native water, altloc-interaction, phantom-H or bonding claim.

The bounded parser accepts a literal ASCII-space chain column only when SEGID
columns 73–76 are exactly four ASCII spaces; a tab is not a blank space here.
A named single-character chain remains supported with either blank or nonblank
SEGID. Probe's `probe.c:2644–2654` substitutes SEGID for a blank chain,
and `probe.c:5434–5442` writes the effective chain in raw contact labels. The
contract explicitly refuses that identity-changing layout rather than inventing
a SEGID-to-chain translation. The inspected `probe.c` SHA-256 is
`581ad911b362af3910a92714f1d8a65098ecee42436c0f301514f3fa070017df`.

Numeric fields have distinct ASCII lexical boundaries. MODEL reserved columns
7–10 must be exactly four ASCII spaces; its identity in columns 11–14 must match
`[+-]?[0-9]+` after removing only ASCII-space padding and must be positive.
The original four-character residue field in columns 23–26 must match
` *-?[0-9]+`, with no stripping: leading ASCII spaces, an optional minus sign and
decimal digits are supported. A plus sign, internal or trailing spaces and
hybrid-36 residue identities are refused. XYZ, occupancy and B fields, after
removing only ASCII-space padding, must match
`[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)`: an optional sign, at least one decimal
digit and at most one decimal point. Integer-form real values, `.5` and `1.` are
supported; exponent/underscore forms, blank tokens and malformed or partly parsed
values are refused before conversion. Finite-value and nonnegative-occupancy
checks remain in force, as does the subsequent binary32 occupancy rounding.
Probe's occupancy reader (`readPDBrecs.c:212–214`, SHA-256
`f1a6d7d8f2267599b9344f3b65f7ba6f20dd6b7b2eed51635ebcb7ba20c73bec`) uses
`utility.c:86–114::parseReal` (SHA-256
`79d91dfa059ad97cf0dbc7fb2dae5549427e69ad0819a55aa3b580cd79c543ae`). That parser
reads the prefix of `1e-2` as 1, whereas Python `float` reads 0.01. The bounded
contract refuses the token instead of emulating vendor prefix parsing or
claiming that an arbitrary Python numeric token predicts native selection.

The distinct residue boundary follows `readPDBrecs.c:182–188` and
`hybrid_36_c.c:106–124` (SHA-256
`05d4a944a68de05c199690387d41b728815f3f27339fe2a6bf5e94f428c70a99`). The contract
supports only the stated decimal subset and does not implement hybrid-36.
The MODEL reader instead calls `parseInteger(line, 6, 8)`
(`readPDBrecs.c:149–158`; `utility.c:59–83`, source identities above). Requiring
literal spaces in its reserved columns prevents a prefix there from supplying a
different native MODEL identity than the contract's columns 11–14. These source
checks do not attest to native execution or membership.

An optional retained selection report must bind the complete material/argv/source
identity. Its selected keys must exist in the prepared coordinates; its raw
contact endpoints, replayed numerator and denominator counts must agree. In both
supported routes, reported source keys must be a subset of reported target keys:
source `ogtN not water` implies target `ogtN` under the same global filters
(`probe.c:2673–2682`, source identity above). Equality is not required; target-only
water keys are allowed. This is a necessary consistency check on supplied reports,
not an inference of native selected keys or membership completeness. The
PHENIX path requires retained count output as well. Its denominator keys must
also satisfy the source occupancy predicate and equal the reported contact-source
keys, because the supported count/source operations use the same input and
selector. The legacy unfiltered denominator deliberately keeps its separate rule.
Changed source/input/argv/raw
bytes invalidate the old report binding. `compare_population_evidence` rebuilds
both sides from actual materials rather than trusting a submitted receipt digest.
It requires the same original-model bytes and complete reported populations, and
exposes selection, denominator, hydrogen-inventory, preparation and contact-rule
differences separately.
The hydrogen/deuterium inventory is ordered by its complete atom key before
hashing, retaining every recorded atom property. Reordering otherwise identical
PDB records does not change that inventory; the prepared-model SHA-256 still
preserves the exact byte-order difference.

## Evidence that is still unavailable

Neither `-dumpatominfo` nor `-DUMPATOMS` supplies a selected-key ledger:
Probe `probe.c:1115–1148` emits only a selected count for the former;
`probe.c:402–419` dumps loaded non-phantom atom information for the latter.
Native pair compatibility also excludes incompatible nonblank altlocs
(`probe.c:2846–2848`). Reconstructing a simple occupancy condition or counting
the loaded model cannot establish all those native selections.

Consequently an absent selection report stays `unavailable_selected_membership`,
even if a native count or plausible score is present. A consistent supplied
report is labelled `retained_report_consistent_not_native_attestation`:
validating its internal consistency does not authenticate its production or prove
native membership completeness. Owned fixture reports are explicitly synthetic.
Disagreement between the bound synthetic flag and the report's origin declaration
is rejected. Coherently changing both declarations and regenerating the binding
does not authenticate how the evidence was produced; neither declaration is an
anti-fabrication mechanism.
The contract always keeps native execution, preparation execution, scientific
comparison and counting-only causation unestablished, and criterion bindings
empty. This is useful prospective retention/admission groundwork, not a claim
that the missing 1SAR native population observations now exist.

In particular, identical hydrogen coordinates do not isolate a counting effect:
the selected atom sets, denominator and contact definition may still differ.
No occupancy mask, native algorithm, threshold or historical score is changed.
The separate Stage3 U07 standardized nuclear/no-flip versus as-output contracts
and their frozen fixtures are unchanged. Study readiness, calibration independence
and development-tier coverage remain outside this correction.

## Reproducible checks

Run `uv run --locked --extra benchmark -- python scripts/test_onesar_t05_population.py`.
The tests cover the committed archive member; strict occupancy boundaries;
water/H/D/altloc/insertion identities; the unfiltered legacy denominator;
producer-specific contact rules; changed material/argv/source bindings;
malformed, duplicate or foreign keys; mismatched counts; absent/count-only
membership; complete owned synthetic reports with proper source/target subsets;
blank-chain/SEGID layout boundaries; and accepted signed decimal versus refused
exponent, underscore and malformed numeric fields. They also preserve ordinary
and negative residue identities while refusing residue plus/trailing-space forms,
and preserve canonical/plus MODEL identities while refusing nonblank reserved
padding. The synthetic contact-label
helper preserves the blank chain column when exercising the supported blank-chain
case. The tests preserve original data
and invoke no native tool. PR-level full validation and exact-head CI are recorded
separately, not asserted by this amendment before those checks run.
