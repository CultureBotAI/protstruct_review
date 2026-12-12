# Recovered control baseline identities — 2026-12-12

Twelve retained baseline files have now been located for 7R2H, 6Q01 and 2VXN.
Their SHA-256 and byte sizes were checked on the supplied M5 copies after a
complete four-file 2VXN canary. **Ten match their historical reference; the
7R2H and 6Q01 MTZs instead match later Round 8 files.** This is a whole-file
identity result, not a new coordinate measurement, reflection-membership audit
or independent evaluation of refinement quality.

The [machine-readable record](data/control_baseline_identities_2026-12-12.json)
contains every case, role, filename, observed hash/size, historical hash and
source selector. Raw cache files remain external; this change does not embed
them or rewrite any historical input. The earlier
[case matrix at its reviewed commit](https://github.com/CultureBotAI/protstruct_review/blob/70b30e21f7904510ea9e3721671ce0ad69bc8a3f/ref/research/retained_case_evaluator_qualification_2026-12-12.md)
correctly described the earlier bounded M5 search. This dated follow-up updates
availability for these twelve baseline files without changing that record or
promoting missing endpoints. It implements
[#1986](https://github.com/CultureBotAI/protstruct_review/issues/1986), supporting
DQ01/#1047 and DQ05/#1048 rather than closing either broader requirement.

## What was recovered

| Historical context | Deposited PDB | Structural CIF | Validation XML | MTZ |
|---|---|---|---|---|
| 7R2H, Round 4 | Exact enrollment identity | Exact enrollment identity | Exact enrollment identity | Historical mismatch; exact later Round 8 post-write identity |
| 6Q01, Round 4 | Exact enrollment identity | Exact enrollment identity | Exact enrollment identity | Historical mismatch; exact later Round 8 post-write identity |
| 2VXN, Round 9 | Exact Round 9 identity | Exact enrollment identity | Exact enrollment identity | Exact Round 9 identity |

For 7R2H and 6Q01, the reference hashes come from the
[Round 2 enrollment](data/negative_control_round2_enrolled.json) used by the
historical Round 4 case matrix. The [Round 4 rows](data/negative_control_round4_recover.json)
do not themselves retain input hashes; these are not newly authenticated
execution-time Round 4 digests. The [2VXN Round 9 row](data/negative_control_round9_anis.json)
directly declares model and MTZ hashes; its structural-CIF/XML references come
from enrollment. Structural CIF is not a ligand-restraint dictionary, and the
PDB hash alone does not identify a REFMAC structural-CIF baseline input.

## The two MTZ mismatches and the limit of the chain

| Case | Historical enrollment MTZ | Round 6 post-strip = Round 8 pre-write | Observed = Round 8 post-write |
|---|---|---|---|
| 7R2H | `ecf8fa25…197aa7` | `59291a98…d27e02` | `c4e84836…1804e` |
| 6Q01 | `5ea2d592…89b7c` | `b51181cc…08aef4` | `4eb2de8b…d0623c` |

Full hashes and exact JSON pointers are in the companion. The
[Round 6 migration record](data/negative_control_round6_hygiene.json) stores
post-strip hashes. The [Round 8 authorized write events](data/negative_control_round8_closeout.json)
bind each pre-write and post-write identity and report patched wavelengths
0.8265 Å for 7R2H and 0.8211 Å for 6Q01. The observed files match those
post-write identities exactly.

The [migration source](../../scripts/bench_round6.py), `migrate_entry`, could
use an existing durable file, copy from the old cache, or refetch before
stripping. It retains no pre-strip whole-file hash for these cases and does
not identify which route supplied each input. Its recorded
`obs_identity_preserved=true` and Round 8's `fingerprints_identical=true`
describe the historical KEEP-column fingerprint comparisons. The fingerprint
method uses float32 column bytes and truncated SHA-256 strings; this verifier
does not repeat it. The [patch source](../../scripts/bench_round8.py) documents
the later wavelength operation, while the retained event supplies its hashes.

Consequently, the Round 6→8 identity join **does not bridge back to the earlier
Round 4 MTZ**. It does not independently establish exact historical reflection
membership, free-set retention or estimator equivalence. The two observed MTZs
must stay labeled as later files, not replacements for the missing earlier
reflection inputs.

## Verify the record or supplied bytes

From a checkout with the repository-selected Python 3.12:

```bash
uv run --locked --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py
```

Default mode checks the committed observation record against pinned historical
JSON and method sources. It explicitly reports `cache_files_reobserved=0` and
does not claim to reopen external files absent from a clean checkout. No
licensed tools, structure parsing, MTZ parsing or network access are used.

To verify an available directory containing the twelve recorded filenames:

```bash
uv run --locked --extra benchmark -- python scripts/adhoc/check_control_baseline_identities_2026_12_12.py --cache-dir /path/to/supplied-cache
```

This mode requires all twelve regular files, checks their actual SHA-256 and
sizes, and reports ten historical matches plus two expected historical
mismatches. A different supplied file is refused; the expected historical
mismatches are not silently treated as matches. `--case 2VXN` with `--cache-dir`
limits byte re-observation to four files and reports partial cache coverage;
it does not complete the twelve-file check. `--emit-record --cache-dir ...`
requires all twelve files and prints the deterministic source-bound record to
stdout. Generation does not establish when the original files were created.
The checker writes no inputs or cache files. Contradictions return exit 2.

The focused tests use small, explicitly synthetic byte fixtures for admission
and refusal behavior. Those tests are not structural evidence. Actual supplied-
cache verification remains a separate retained execution receipt.

## Review and original observation record

A separate read-only AGY review found three issues, each filed before its
correction. [#1987](https://github.com/CultureBotAI/protstruct_review/issues/1987)
separates the JSON matrix's path/URL/hash from the readable report URL.
[#1988](https://github.com/CultureBotAI/protstruct_review/issues/1988) adds
regressions through the real complete, partial, generation and CLI paths using
owned synthetic bytes.
[#1989](https://github.com/CultureBotAI/protstruct_review/issues/1989) adds
genuine boolean/integer equality collisions and refusal of a symlink whose
target holds the exact valid bytes. The latter two findings concern test
coverage; they do not invalidate the retained twelve-file identity observation.

The review used AGY 1.5.29 with requested route `gemini-4-neon-xhigh` and effort
`xhigh`; retained session metadata identifies “Gemini 4 Neon (Extra High)”.
That identifies the client/session routing record, not independently attested
remote model execution. Read-only action records and unchanged candidate hashes
establish the source-review boundary. Corrected-source review and validation
are separate from that original review.

The [candidate-01 archive](../../scripts/adhoc/source_history/control_baseline_candidate01_2026_12_12/README.md)
preserves the original helper, seventeen-test source/output, generated record
and actual source-only/full-cache/partial-cache receipts unchanged. It is a
retrospective copy, explicitly retaining the initial citation defect. Later
checks use the same supplied cache; correcting citation metadata or test
coverage does not create a new scientific measurement or alter those bytes.

## What remains unavailable

The follow-up search included ignored files in the M1 benchmark cache, project
`data`, `ref`, `agent-work` directories and documented temporary work paths. It
did not locate the original Round 4 perturbed/recovered endpoints for 7R2H and
6Q01 or the Round 9 regenerated endpoint for 2VXN. Archive contents, Git object
stores and unrelated directories were outside that search. This remains a
bounded absence statement, not a global one. Other rounds cannot substitute
for these endpoint roles.

The new baseline identities improve reproducibility and make input roles more
precise. They do not supply the missing endpoint measurements or independently
qualify historical atom/HKL populations. No native refinement, controller run,
download, scientific policy change, readiness promotion or new benefit claim
was performed. Existing scientific holds and historical records remain intact.
