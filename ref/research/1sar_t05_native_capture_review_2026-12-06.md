# T05 native-capture review accounting — 2026-12-06

This note records implemented scoped corrections for the #1006 adapter/evidence
change. Acceptance requires focused checks and read-only review. An
"Implemented fix" row does not claim completed independent fix review or merge
readiness. Final locked full QC, exact-head Linux/macOS CI and issue disposition
are separate acceptance records maintained in the PR; this note does not assert
those outcomes. Issues close only when their complete delivered scope lands.
No scoped correction admits a scientific result.

## Output grammar and population contracts

Sources: [legacy helper](../../scripts/bench_t05_clashscore_h.py),
[legacy replay](../../scripts/bench_dictionary_loaded_reduce.py),
[native population contract](../../scripts/onesar_t05_native_population.py),
and their owned tests, including
[native population tests](../../scripts/test_onesar_t05_native_population.py).

| Issue | Scoped correction | State |
|---|---|---|
| [#1885](https://github.com/CultureBotAI/protstruct_review/issues/1885) | Strict ASCII decoding refuses corrupt contact output instead of treating discarded bytes as measured zero. | Accepted fix |
| [#1890](https://github.com/CultureBotAI/protstruct_review/issues/1890) | The observer trace grammar requires LF-only records. | Accepted fix |
| [#1892](https://github.com/CultureBotAI/protstruct_review/issues/1892) | Product and owned fixtures use Probe's actual empty-label / `1->2` raw prefix. | Accepted fix |
| [#1893](https://github.com/CultureBotAI/protstruct_review/issues/1893) | Necessary occupancy checks cover observed prepared targets as well as sources; they do not infer membership. | Accepted fix |
| [#1894](https://github.com/CultureBotAI/protstruct_review/issues/1894) | Blank atom-type fields and self-contact rows are refused. | Accepted fix |
| [#1895](https://github.com/CultureBotAI/protstruct_review/issues/1895) | H/D coordinate comparison is keyed by atom identity, independent of prepared-row order. | Accepted fix |
| [#1896](https://github.com/CultureBotAI/protstruct_review/issues/1896) | Each stock/observer literal `argv[0]` joins its own declared executable path. | Accepted fix |
| [#1897](https://github.com/CultureBotAI/protstruct_review/issues/1897) | Raw numeric fields require the native writer's fixed-decimal precision. | Accepted fix |

## Capture, invocation and retained evidence

Sources: [capture wrapper](../../scripts/onesar_t05_phenix_capture.py),
[diagnostic/replay driver](../../scripts/onesar_t05_diagnostic.py),
[capture tests](../../scripts/test_onesar_t05_phenix_capture.py), and
[driver tests](../../scripts/test_onesar_t05_diagnostic.py). The prospective
[capture plan](1sar_t05_native_capture_plan_2026-12-06.md) and
[trim-completion amendment](1sar_t05_trim_completion_amendment_2026-12-06.md)
state the retained source/interpretation boundaries.

| Issue | Scoped correction | State |
|---|---|---|
| [#1891](https://github.com/CultureBotAI/protstruct_review/issues/1891) | Singleton-empty-list stdin preserves the vendor transport's newline semantics. | Accepted fix |
| [#1898](https://github.com/CultureBotAI/protstruct_review/issues/1898) | CLI helper definitions are available before invocation. | Accepted fix |
| [#1899](https://github.com/CultureBotAI/protstruct_review/issues/1899) | Handles the repository `bench_t05_clashscore_h` imported alias at its actual call site. | Accepted fix |
| [#1900](https://github.com/CultureBotAI/protstruct_review/issues/1900) | Preparation, executable, dictionary and source identities are joined explicitly. | Accepted fix |
| [#1902](https://github.com/CultureBotAI/protstruct_review/issues/1902) | Printable Probe output is bound to the actual capture, separately from primary output. | Accepted fix |
| [#1903](https://github.com/CultureBotAI/protstruct_review/issues/1903) | Validation precedes final success publication. | Accepted fix |
| [#1904](https://github.com/CultureBotAI/protstruct_review/issues/1904) | Successful START parent evidence can be replayed portably. | Accepted fix |
| [#1906](https://github.com/CultureBotAI/protstruct_review/issues/1906) | Reported version evidence joins the executed identity. | Accepted fix |
| [#1908](https://github.com/CultureBotAI/protstruct_review/issues/1908) | Authoritative primary/count calls retain their actual stdin. | Accepted fix |
| [#1909](https://github.com/CultureBotAI/protstruct_review/issues/1909) | Retained stderr is assessed by the supported predicate. | Accepted fix |
| [#1910](https://github.com/CultureBotAI/protstruct_review/issues/1910) | Uses an exact short prepared copy and preflights the file operand against a 255 encoded-byte limit, protecting the vendor's 256-byte buffer. | Accepted fix |
| [#1911](https://github.com/CultureBotAI/protstruct_review/issues/1911) | The trim-255 caller interpretation is bound to exact source and binary identities; raw status 255 remains retained. | Accepted fix |
| [#1912](https://github.com/CultureBotAI/protstruct_review/issues/1912) | Non-trim caller/status metadata follows the actual call path. | Accepted fix |
| [#1914](https://github.com/CultureBotAI/protstruct_review/issues/1914) | The wrapper uses CLI-equivalent `save_modified_hierarchy=False`. | Accepted fix |
| [#1917](https://github.com/CultureBotAI/protstruct_review/issues/1917) | Offline guards bind process/request records and join each standalone/PHENIX consumed-original input `path`/`resolved_path` to the recorded `original.pdb`. | Implemented fix |
| [#1918](https://github.com/CultureBotAI/protstruct_review/issues/1918) | Offline consistency guards join per-call originals and aggregate records. | Implemented fix |
| [#1920](https://github.com/CultureBotAI/protstruct_review/issues/1920) | Reads the retained version record at `versions/versions.json`. | Implemented fix |
| [#1922](https://github.com/CultureBotAI/protstruct_review/issues/1922) | Uses the full retained `verify_observer_build.binary` identity from live-file-verification evidence, without live binary reads during replay. | Implemented fix |
| [#1924](https://github.com/CultureBotAI/protstruct_review/issues/1924) | Reuses portable build success, recipe, source-closure and retained-log admission during offline replay, without live tool reads. | Implemented fix |

## Build, witnesses, provenance and validation

Sources: [observer build/trace implementation](../../scripts/onesar_probe_observer.py),
[observer include](../../scripts/adhoc/onesar_probe_observer_v1.c),
[observer tests](../../scripts/test_onesar_probe_observer.py),
[build-glue provenance](../../scripts/adhoc/2026_12_06_probe_observer_build.md), and
the [failed-attempt source index](../../scripts/adhoc/source_history/2026_12_06_t05_failed_attempts01_02.index.json).

| Issue | Scoped correction | State |
|---|---|---|
| [#1886](https://github.com/CultureBotAI/protstruct_review/issues/1886) | The legacy helper withdraws its causal-separation claim. | Accepted fix |
| [#1887](https://github.com/CultureBotAI/protstruct_review/issues/1887) | Sequencing interpretation is attributed to the coordinator, without inventing a human waiver. | Accepted fix |
| [#1888](https://github.com/CultureBotAI/protstruct_review/issues/1888) | The owned temporary-directory fixture handles the macOS path alias correctly. | Accepted fix |
| [#1889](https://github.com/CultureBotAI/protstruct_review/issues/1889) | The compiler environment is recorded exactly. | Accepted fix |
| [#1901](https://github.com/CultureBotAI/protstruct_review/issues/1901) | An actual owned generated-HB control supplies the separately identified witness. | Accepted fix |
| [#1905](https://github.com/CultureBotAI/protstruct_review/issues/1905) | The observer binds the exact 28-file build-source closure. | Accepted fix |
| [#1907](https://github.com/CultureBotAI/protstruct_review/issues/1907) | Exact build glue is archived retrospectively, with no pre-execution chronology claim. | Accepted fix |
| [#1913](https://github.com/CultureBotAI/protstruct_review/issues/1913) | The attempt02 command transcription is corrected by annotation; the original erroneous note remains unchanged. | Accepted fix |
| [#1915](https://github.com/CultureBotAI/protstruct_review/issues/1915) | The retained test patches the correct module targets. | Accepted fix |
| [#1916](https://github.com/CultureBotAI/protstruct_review/issues/1916) | The initial snapshot's directory-symlink failure remains explicit; the later inventory handles literal symlinks. | Accepted fix |
| [#1919](https://github.com/CultureBotAI/protstruct_review/issues/1919) | Corrects this audit's imported-alias attribution and filename-buffer description; source and native evidence are unchanged. | Accepted fix |
| [#1921](https://github.com/CultureBotAI/protstruct_review/issues/1921) | Corrects the retained-fixture import indentation; the first failed run remains recorded as zero tests executed. | Implemented fix |

## Native source versions and later offline guards

The [attempt03/04/control01 source index](../../scripts/adhoc/source_history/2026_12_06_t05_attempts03_04_control01.index.json)
maps the actual execution-time driver to its immutable archive at SHA-256
`359e99e5070921a45ab6a90752fd61caba601bbc0219d4f5778059299a9d78b4`.
The successful START attempt04 and owned control used capture helper SHA-256
`255f962fca04059a680a87343fff35c13c8f772e731153ae562957d2d1d66c70`.
Their completion is operational only. Attempts01/02/03 remain failed with their
original helper versions, raw outputs and manifests preserved.

The later #1917/#1918/#1924 offline guards belong to the current candidate driver.
They were not present in the archived execution-time driver and must not be
retroactively represented as controls applied during those native runs. Their
acceptance uses retained bytes and owned regressions; no new native run is
required to repair these replay checks. The indices preserve execution-time
identities independently of later source fixes.

Source/native-evidence review found no new scientific-interpretation finding;
later review and validation findings are individually tracked above. Earlier
focused passing cohorts overlap and are not summed into a cumulative validation
count. Final merge acceptance separately requires the locked full gate, final
fix review and exact-head platform CI, with results bound to the reviewed head
in the PR record. No issue closure, merge, batch, calibration-independence claim
or broader scientific-readiness promotion follows from this note. The existing
study and REFMAC holds remain in force.
