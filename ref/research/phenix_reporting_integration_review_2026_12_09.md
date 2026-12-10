# Retained PHENIX reporting integration — review record (2026-12-09)

[Implementation issue #1948](https://github.com/CultureBotAI/protstruct_review/issues/1948)
covers historical 1SAR job import, retained refinement-capture reporting through
the installed Python API, CLI and read-only MCP interface, and one qualified
native reporting pilot. The historical import keeps unobserved execution fields
unavailable. The local MCP exchange does not establish PHENIX agent-host
compatibility or refinement benefit.

The [pilot plan](phenix_installed_reporting_pilot_2026_12_08.md) was registered in
[result-free commit 1ce28c6](https://github.com/CultureBotAI/protstruct_review/commit/1ce28c6275379f7ac9f8ac9eeec8166a73887364)
before the native run. The [result note](phenix_installed_reporting_pilot_2026_12_09_results.md)
links the immutable capture, source history, corrected replay and installed
acceptance receipts. The original native and worker return codes are 0; the
original outer collector return code is 2. Corrected offline replay returned 0
without repeating native execution or rewriting the original failure.

Reflection retention remains `not_preserved`: 11 invalidated input HKLs,
7,228 to 7,217 eligible rows, 723 free rows retained, and 14 added all-NaN rows.
Operational capture completion does not admit a scientific benefit comparison.
Study readiness, provider selection and criterion bindings remain unchanged.

## Filed findings and corrections

Every finding below was filed before correction. Separate read-only source and
fix reviews accepted the bounded changes. Test-first evidence distinguishes
intended missing refusals from fixture/setup failures. All eleven findings and
the implementation issue remain open pending final validation, CI and landing.

| Finding | Correction and regression evidence |
| --- | --- |
| [#1956 — model/data crystal context](https://github.com/CultureBotAI/protstruct_review/issues/1956) | The [qualifier](../../scripts/adhoc/qualify_phenix_reporting_pilot_2026_12_08.py) retains both raw contexts, uses exact finite Decimal cell equality and the fixed P212121/19 correspondence. Eight coherently resealed missing/mismatched-context cases failed against the old helper; the corrected [12-test suite](../../scripts/test_qualify_phenix_reporting_pilot.py) and separate fix review passed. No tolerance or general symmetry-equivalence claim was added. |
| [#1957 — empty required outputs](https://github.com/CultureBotAI/protstruct_review/issues/1957) | The [collector](../../scripts/phenix_refinement_capture.py) requires minimally appropriate PDB, MTZ and continuation-DEF content for operational completion while retaining invalid bytes. Six old-source failures in the [collector tests](../../scripts/test_phenix_refinement_capture.py) cover empty/wrong role content. A separate positive keeps unavailable selected-column retention distinct from invalid output. |
| [#1958 — incomplete chemistry closure](https://github.com/CultureBotAI/protstruct_review/issues/1958) | The [collector](../../scripts/phenix_refinement_capture.py) requires all 18 fixed START component/source mappings exactly once. Five missing/duplicate/wrong-component or source cases exposed the old admission gap in the [collector tests](../../scripts/test_phenix_refinement_capture.py). Raw atom-name coverage still does not prove assigned restraints. |
| [#1959 — refusal tests masked by report mismatch](https://github.com/CultureBotAI/protstruct_review/issues/1959) | The [collector tests](../../scripts/test_phenix_refinement_capture.py) now require named errors and coherent downstream records. An isolated guard-omission control demonstrates that a later persisted-report mismatch cannot satisfy the intended build refusal. The working collector was not altered for that control. |
| [#1960 — nonregular initial manifest](https://github.com/CultureBotAI/protstruct_review/issues/1960) | The [collector](../../scripts/phenix_refinement_capture.py) applies regular-file admission before initial JSON reads. The [owned FIFO regression](../../scripts/test_phenix_refinement_capture.py) first exposed the blocked read under a bounded child timeout; the corrected CLI refuses with exit 2 and no accepted report. |
| [#1963 — incomplete final inventory check](https://github.com/CultureBotAI/protstruct_review/issues/1963) | The [capture reader](../../scripts/retained_refinement_capture_job.py) rechecks the complete admitted inventory after report/pair assembly. Three [changed/added/missing artifact cases](../../scripts/test_retained_refinement_capture_job.py) call real replay before mutation and first demonstrated missing refusals. All 18 reader tests and separate fix review passed. |
| [#1966 — protected-output writes before refusal](https://github.com/CultureBotAI/protstruct_review/issues/1966) | The [installed acceptance helper](../../scripts/adhoc/refinement_package_smoke_2026_12_08.py) admits source, descriptor, evidence and output locations before mkdir or receipt writes. Two [owned destination negatives](../../scripts/test_refinement_package_smoke.py) exposed the earlier writes; the corrected negatives preserve their input trees and the external positive reaches normal receipt creation. |
| [#1967 — unchecked historical producer claims](https://github.com/CultureBotAI/protstruct_review/issues/1967) | The [acceptance helper](../../scripts/adhoc/refinement_package_smoke_2026_12_08.py) requires the four unique header fields, producer-only status, exact output subject/artifact, values, units and source locators. Ten [mutated-report negatives](../../scripts/test_refinement_package_smoke.py) exposed the gap; the genuine positive remains producer-reported. API/CLI/MCP agreement alone is not this assertion. |
| [#1968 — invented guide status](https://github.com/CultureBotAI/protstruct_review/issues/1968) | The [installed guide](../installable_beta.md) and [reader guide](../retained_refinement_job.md) name the emitted nested `capture_report.status: operational_capture_complete` and `scientific_status: informational_only`. Separate review verified the actual applied documentation against the collector fields. No runtime change was needed. |
| [#1970 — tuple/list replay mismatch](https://github.com/CultureBotAI/protstruct_review/issues/1970) | The [collector](../../scripts/phenix_refinement_capture.py) normalizes only its assessed audit to strict JSON before persistence/comparison. Canonical T03 bytes and full report equality remain unchanged. The [serialized nonempty-HKL regression](../../scripts/test_phenix_refinement_capture.py) reproduced the error, then passed with relocation and changed/removed/added-HKL or promoted-status refusals. All 25 collector and 18 reader tests passed; actual offline replay and installed reporting retain `not_preserved`. |
| [#1971 — overstated preservation wording](https://github.com/CultureBotAI/protstruct_review/issues/1971) | The [result note](phenix_installed_reporting_pilot_2026_12_09_results.md) now names installed source, resource, example and documentation files rather than all installed files. Normal CLI bytecode caches are excluded from the receipt comparison. Separate review accepted the sentence-only correction; receipts and runtime behavior were unchanged. |

## Acceptance boundaries

The earlier result-free candidate passed the required locked Python 3.12 gate
and historical-slide suite before registration. That gate does not qualify the
later final evidence/documentation delta. Focused corrections also passed Ruff;
the four collector findings #1957–#1960 shared a corrected 24-test run after
exactly twelve intended test-first failures and no setup errors.

The installed checkpoint covers Python 3.12 wheel/base, the local SDK stdio
interface, direct sdist installation and Python 3.11 base. Historical, owned
complete, owned incomplete and actual-capture reports remain distinguishable.
Inputs, helper and installed source/resources/examples/docs were preserved;
normal CLI bytecode caches were outside that comparison. The initial refused
checkout-local descriptor setup remains retained. The result note records the
checkpoint artifact hashes and accepted receipts; those artifacts are not
silently relabelled as final release assets.

The package workflow correction [#1969](https://github.com/CultureBotAI/protstruct_review/issues/1969)
belongs to the package dependency. Its ordinary feature-branch integration must
preserve this branch's reviewed changes and the original pilot registration;
it does not justify a native retry.

The final source/evidence set still requires the locked benchmark/render gate,
explicit historical-slide checks, verified committed-set review coverage and
green exact-head Ubuntu/macOS CI. Final release artifacts must bind the final
installed payload and documentation. This record claims no completed merge,
issue closure, release, scientific readiness promotion or PHENIX host execution.
