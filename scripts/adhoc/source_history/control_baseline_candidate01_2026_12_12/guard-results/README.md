# Guard-control result publication

The unmodified archived helper passed all seven selected methods. Each
independent weakened copy then failed the intended regression assertions:

| Control | Test methods | Observed assertion failures | Process exit |
|---|---:|---:|---:|
| Baseline | 7 | 0 | 0 |
| 01 cache scope | 1 | 2 | 1 |
| 02 selected-subset counts | 1 | 2 | 1 |
| 03 generation verification | 1 | 1 | 1 |
| 04 emit plus partial-case refusal | 1 | 1 | 1 |
| 05 typed equality | 2 | 2 | 1 |
| 06 valid-target symlink refusal | 1 | 1 | 1 |
| 07 whole-record citation binding | 1 | 4 | 1 |

No setup/error failures occurred. Every verdict was accepted and the complete
recipe exited 0. Failures are intentional test-sensitivity evidence from
owned synthetic fixtures, not product failures or scientific measurements.

This directory retains the original path-independent status, test-name,
verdict, timestamp and source-pin receipts, plus the passing baseline output.
The fifteen path-bearing original summary, traceback and unified-diff files
remain byte-exact in canonical Task 8466 evidence at
`publication-withdrawals01/`, with the complete original execution at
`guard-controls-attempt01/`. The full original summary is separately retained
as `guard-controls-attempt01.log`. These are coordination-relative locations,
not files promised inside an installed package or this public directory.

`raw-output-sha256.txt` records the exact hashes and relative names of those
fifteen original streams. This public table is a summary, not a normalized or
replaced raw transcript. The withdrawal follows
[#1990](https://github.com/CultureBotAI/protstruct_review/issues/1990), filed
before correction. It avoids publishing local workstation paths while
preserving every original byte, failure and source version. The existing
recipe can reproduce fresh controls from its pinned inputs; no controls or
native observations were rerun for this publication correction.
