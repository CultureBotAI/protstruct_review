# Milestone evidence amendments — review record, 2026-12-05

This record covers three bounded source/contract changes from main
`d6fe2440d434747276eb7b328235d2605ecb637c`. It does not report a new scientific
run or assert completion of the study. The validation status below is an
authoring checkpoint; combined full validation, final independent review and
exact-head CI remain pending at this point.

## Delivered source and remaining boundaries

| Issue | Bounded change | Remaining boundary |
|---|---|---|
| [1104](https://github.com/CultureBotAI/protstruct_review/issues/1104) | The content-only `slides_2026-12-05_1sar_hydrogen_disclosure` amendment adds `S20h` after historical `S20`. Its exact Attempt03/04 source table and retained-byte test distinguish H-free output PDB from H-bearing companion mmCIF under the settled `MAKE HYDR All / HOUT No` policy. | Written atom counts do not establish exact internal active scatterers. Both attempts remain diagnostic and scientifically unadmitted. The Nov6 package and figures remain unchanged; no rendered/hosted deck update is claimed. |
| [1478](https://github.com/CultureBotAI/protstruct_review/issues/1478) | `verify_rsleep_custody_ordering_contract` replays the existing comparative packet auditor over materialized packet and artifact bytes before accepting a start. It binds the returned audit to target, trajectory, arm, track, session, schedule and seal, and retains canonical packet, serialized bytes and artifact identities separately. | This is consistency of supplied synthetic material, not runtime/enclave attestation or scientific freeze authority. Pending human entries remain unavailable for starts. Stage3 runtime events remain zero and the actual-trajectory readiness hold remains unresolved. |
| [1006](https://github.com/CultureBotAI/protstruct_review/issues/1006) | `onesar_t05_population.py` retains/replays producer-specific contact and denominator definitions with source/input/argv bindings. It distinguishes standalone `ogt33` with the legacy unfiltered non-HOH denominator from the inspected PHENIX-derived `ogt1` route for the retained input. | A missing native selected-key report remains unavailable; a consistent report is not authenticated native membership. Matching H coordinates does not isolate counting effects. No mask, native algorithm, threshold or historical result is changed. |

The source details and exact limitations are in the [deck amendment](../../data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/README.md),
[custody amendment](phenix_custody_packet_replay_2026-12-05.md), and
[population amendment](1sar_t05_population_amendment_2026-12-05.md).
These changes do not resolve calibration independence, missing development-tier
coverage, real cohort enrollment, provider selection or the wider study design.

## Findings recorded before correction

The independent deck review found no actionable finding. Custody and population
reviews produced the following scoped findings, each filed before its correction.
All remain open pending acceptance and landing; no issue closure is asserted here.

| Finding | Correction and regression evidence | Status at this checkpoint |
|---|---|---|
| [1873](https://github.com/CultureBotAI/protstruct_review/issues/1873): artifact-mutation test expected the wrong refusal diagnostic | The test now expects the existing narrow digest/length mismatch message. The actual byte mutation, `ValueError` requirement and validly signed downstream chain are unchanged; product code was not changed for this correction. | The focused custody run executed 34 tests and failed only this assertion. The corrected targeted method subsequently passed; independent fix review found no further finding. The failed log is retained. |
| [1874](https://github.com/CultureBotAI/protstruct_review/issues/1874): same-cardinality PHENIX denominator substitution escaped validation | Denominator keys must satisfy the inspected occupancy predicate and equal the reported contact-source keys for the supported same-input/same-selector route. Regressions cover both zero occupancy and a passing-occupancy key absent from the contact-source population. The legacy denominator remains separate. | Test-first evidence demonstrated acceptance of the invalid substitution before the fix. The corrected population suite passes; independent fix review found no further finding. |
| [1875](https://github.com/CultureBotAI/protstruct_review/issues/1875): source prediction omitted Probe's binary32 occupancy storage | The source prediction rounds the parsed occupancy through binary32 before comparison with the binary64 selector expression. It correctly distinguishes decimal `0.33` under `ogt33` from exactly represented `0.50` under strict `ogt50`. These are source predictions, not native observations. | Test-first evidence demonstrated the incorrect `0.33` exclusion before the fix. The corrected population suite passes; independent fix review found no further finding. |
| [1876](https://github.com/CultureBotAI/protstruct_review/issues/1876): prose overstated synthetic-origin protection | The amendment now states that inconsistent declarations are rejected, while coherent declaration changes and a regenerated binding do not authenticate production. No new authentication feature is claimed. | Wording corrected; independent fix review found no further finding. |
| [1877](https://github.com/CultureBotAI/protstruct_review/issues/1877): H/D inventory equality depended on PDB record order | Final integration review found that otherwise identical keyed H/D atoms could report `hydrogen_inventory_equal: false` after record reordering. The bounded correction sorts by complete atom key before hashing, retains atom properties, and leaves the exact raw prepared-model SHA separate. | The test-first 12-test run failed only the new order-equality assertion; the previous 11 tests passed. The correction awaits fresh verification and independent fix review at this checkpoint. |

Before 1877 was identified, the population test-first run contained 11 tests and
failed precisely the two intended new assertions for 1874 and 1875. After those
scoped fixes, all 11 tests and Ruff passed. The later 1877 regression adds a
distinct order-independence check while retaining coordinate/property differences
and raw byte identity; its test-first failure is preserved, and no final
12-test pass is claimed here. Equal H/D inventories still do not isolate a
counting-only cause. The deck's three focused tests and Ruff passed. These bounded
results do not substitute for the required combined gate or final-head CI.

## Vendor source witnesses

PRIMARY read the installed Probe source checkout at commit
`835c2c63dd14b8c30599900b07c2296925cc933c` and measured these source-file SHA-256
identities. Paths are relative to that Probe source repository:

| Source path | SHA-256 |
|---|---|
| `select.c` | `f1a87ead9ebc43a42cd121041916ac33734987dcad142dbdf7a27c0f3c6220f8` |
| `readPDBrecs.c` | `f1a6d7d8f2267599b9344f3b65f7ba6f20dd6b7b2eed51635ebcb7ba20c73bec` |
| `abin.h` | `5fa11874e3e3275ab08b97772cf3d70315f9e9dde52f7cf72a33673e69536f74` |
| `probe.c` | `581ad911b362af3910a92714f1d8a65098ecee42436c0f301514f3fa070017df` |

These pins support the population amendment's source-derived occupancy,
selection and count-output interpretation. They do not attest which source
produced an installed binary, a native invocation, or observed selected atom
membership. The PHENIX wrapper source pin and line anchors are recorded in the
population amendment; its source interpretation has the same execution limit.

## Reproducible checks and source receipt refresh

The new permanent test sources are the reproducible entrypoints; this change
does not introduce a disposable recount/provenance helper or a new helper
framework:

```bash
uv run --locked --extra benchmark -- python scripts/test_slides_2026_12_05_disclosure.py
uv run --locked --extra benchmark -- python scripts/test_phenix_stage3_rsleep.py
uv run --locked --extra benchmark -- python scripts/test_onesar_t05_population.py
```

The custody tests retain genuine complete synthetic positives, validly re-signed
wrong-reference negatives, actual packet/artifact mutations and the separate
signed-start lock check. Canonically equivalent packet JSON retains canonical
identity while its serialized-byte digest is recorded separately. Unavailable
no-start histories and pending-human refusal remain covered. The population
tests keep source predictions, supplied report consistency and unavailable
native observations distinct.

Changing the custody source requires refreshing its source-bound synthetic
bundle and the downstream Stage4 receipts. PRIMARY uses the existing
`build_phenix_stage3_bundle.py --output-dir <fresh-directory>` and
`build_phenix_stage4_bundle.py --bundle-dir <fresh-directory>` entrypoints,
each in a fresh process with the established cold-import contract. Prior copies
and failed checks are preserved in canonical orchestration evidence. Refresh
and combined acceptance are still underway at this checkpoint; no generated
source digest is manually patched to bypass replay.

Required final acceptance remains locked Python3.12 benchmark validation,
explicit historical slides and required plot/bundle coverage, independent
review of the final candidate, exact-head Ubuntu/macOS CI, and preservation of
the 105 raw/830 protected historical files and Attempt04 gates. Provider selection
stays null; development, enrollment, freeze, execution and outcomes flags stay
false; actual outcomes and criterion bindings stay empty. REFMAC follow-up stays
held. No native tool, trial, provider call, scientific-policy change, issue
closure or merge is authorized by this audit record.
