# Original control-baseline candidate — 2026-12-12

These eight files preserve the first executed candidate before the corrections
for [#1987](https://github.com/CultureBotAI/protstruct_review/issues/1987),
[#1988](https://github.com/CultureBotAI/protstruct_review/issues/1988) and
[#1989](https://github.com/CultureBotAI/protstruct_review/issues/1989).
They were copied **after execution and review**, before repairing the live
helper or tests. This is retrospective preservation; the copy does not prove
chronology. Original execution timestamps and receipts remain in the canonical
Task 8466 evidence. The source files use inert `.source` suffixes and are not
the current checker or test entry points.

| Archived file | Original role | SHA-256 |
| --- | --- | --- |
| `checker.py.source` | `scripts/adhoc/check_control_baseline_identities_2026_12_12.py` | `785bf8c2a7a308c72ef55df02dcbed90af9edccb787b4ce44542f1bf19999883` |
| `tests.py.source` | `scripts/test_control_baseline_identities.py` | `ce8a9731a749c41ce6f4c74b3d927aa1545fb57a84ba26df1208f68454fbb5d2` |
| `record.json` | Emitted companion `ref/research/data/control_baseline_identities_2026-12-12.json` | `824ebc10e47789f7d5601538f9e9f300cde0b02c7a9e042196b4776e1338e366` |
| `source-only-check.json` | Source joins without reopening external cache bytes | `0f457e6a12ef56fd0408d01a0e503b43696558d756435c08de8c9d3a86a5181d` |
| `supplied-cache-check.json` | Twelve actual supplied files; ten historical matches and two explicit mismatches | `38b4e979175d5889772eda044b6bc481e04fffd1d3cc61e2691b48a0d1d7368b` |
| `partial-cache-check.json` | Four actual 2VXN files; partial cache coverage, four matches and zero mismatches | `f7c865254cda4709c465c1f860edc9f0ab68f4879100cf1866b11bd71b4904cf` |
| `focused-tests.txt` | Original seventeen tests, 0.074 seconds, OK | `50ee5713c23697ec882cbc7d5dc0c5592f59f1d23b6fdcb4eff3b796efd4771e` |
| `observed-at.txt` | Original recorded helper-execution timestamp, `2026-12-12T07:24:44Z` | `f87e896aa147d0495a5bbb494ae11bca9915e4ac854d513ff58cb2c706718208` |

The original helper and record pair the JSON matrix's correct blob and SHA-256
with a URL for the different Markdown report. That is the preserved #1987
citation defect, not an approved citation or a changed native-file identity.
The original seventeen-test result does not claim the additional complete/
partial route, bool/int collision or valid-target symlink coverage added after
review. The actual full and partial cache checks remain distinct from those
hermetic tests.

## Original commands and result mapping

Commands ran from the control-baselines branch checkout, with its locked
Python 3.12 environment and offline uv. The display below retains the original
command arguments and order except for substituting `$SUPPLIED_CACHE` for the
machine-local external directory ending in
`control-baseline-handoff-20261212/cache-bytes`. This placeholder is a portable
display, not a claim that a variable appeared in the actual invocation. The
literal invocations and working directory are retained in canonical Task 8466
`COMMANDS.md`; no new command is claimed to have run from this archive.

```bash
uv run --locked --offline --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py --emit-record --cache-dir "$SUPPLIED_CACHE"
uv run --locked --offline --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py
uv run --locked --offline --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py --cache-dir "$SUPPLIED_CACHE"
uv run --locked --offline --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py --cache-dir "$SUPPLIED_CACHE" --case 2VXN
uv run --locked --offline --extra benchmark -- python scripts/test_control_baseline_identities.py
uv run --locked --offline --extra benchmark -- ruff check scripts/adhoc/check_control_baseline_identities_2026_12_12.py scripts/test_control_baseline_identities.py
```

The first command's stdout was saved as `generated-record.json`, then copied
to the live JSON companion after exit 0; `record.json` preserves those exact
bytes. The next three stdout streams are the source-only, supplied-cache and
partial-cache JSON files above, respectively. The test stdout/stderr is
`focused-tests.txt`; Ruff's original passing log remains in canonical evidence.
Generation started and finished at `07:24:44Z`; focused acceptance was recorded
at `07:24:54Z`, after the earlier actual four-file 2VXN canary at `07:14:25Z`.

All later identity checks use the same supplied cache, whose original byte and
receipt hashes are retained separately. No raw cache file is distributed by
this archive. Neither the archived nor current checker parses coordinates or
MTZ reflection populations, launches licensed tools, bridges the missing Round
4 MTZ ancestry, or grants scientific admission. No archived file is rewritten
to make a corrected candidate appear to have existed before review.

## Corrected regression controls

`run_guard_controls.sh` is a fixed manual recipe for the seven guard controls
requested by the review. It uses the archived helper/record and the pinned
corrected test file, copying them and seven pinned sources into a fresh owned
fixture directory. It does not edit the checkout or supplied cache. Run it
with a fresh persistent output directory and the absolute path to the locked
Python 3.12 interpreter. Every mutant starts from the unchanged baseline.

The separately dated [guard results](guard-results/README.md) preserve the
portable original status/test/verdict receipts and passing baseline output.
Seven baseline methods passed. The seven mutants produced the expected
2, 2, 1, 1, 2, 1 and 4 assertion failures, respectively, with no setup errors;
the recipe exited 0. These deliberately weakened copies demonstrate test
sensitivity, not product failures or new scientific measurements.

Following [#1990](https://github.com/CultureBotAI/protstruct_review/issues/1990),
the fifteen path-bearing original summary, traceback and unified-diff streams
remain unchanged in canonical Task 8466 evidence. Their relative names and
SHA-256s are retained in `guard-results/raw-output-sha256.txt`; they are not
represented as redacted raw output. The complete fixture copies and invocation
also remain canonical. The repository carries the exact recipe and portable
result metadata rather than local workstation paths or repeated copies of the
seven historical source files. No controls were rerun for this publication
correction.
