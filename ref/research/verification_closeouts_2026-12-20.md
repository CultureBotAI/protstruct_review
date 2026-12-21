# Five engineering issues and their verification boundaries

The source baseline is `bd2dd5e38922dd2dc34d55398c69475fbbfc3a85`.
The 1SAR harness landed in [PR 1007](https://github.com/CultureBotAI/protstruct_review/pull/1007).
The following tests run with owned files and doubles. None of these
checks licenses a scientific rerun or changes the retained Attempt 04 decision.

## Model selection in Stage 3

[#1763](https://github.com/CultureBotAI/protstruct_review/issues/1763)
concerns a caller who supplies sequences with a declared parent digest.
Both the [builder and verifier](../../scripts/phenix_stage3_evaluators.py)
now require an integer of at least one. The
[selector regression](../../scripts/test_phenix_stage3_evaluators.py)
uses the default, 1 and 2 and rejects zero, a negative, both Booleans,
a float and a string. It recomputes each test receipt before checking the
selector so a stale digest cannot explain the refusal. Positive selectors
still leave byte verification and source completeness unassessed.

A search including ignored Python files under `scripts/` also located the
T05 projection and T16 byte-backed routes. These compare explicit selectors
with the available model numbers. The interface population normalizer
already enforces positivity. The bundle supplies model 1 in its example.
The change preserves existing model membership and multi-model policy checks.

## Diagnostics and durable evidence

[#1157](https://github.com/CultureBotAI/protstruct_review/issues/1157)
started as a review of an ad hoc checker. The acceptance evidence here
comes from the following versioned suites. The old checker has no role
in accepting a diagnostic profile.

| Boundary | Independent evidence |
| --- | --- |
| Caller pins and parse order | [Profile tests](../../scripts/test_refmac_diagnostic_profile.py) exercise wrong caller pins, hash and size before parsing, duplicate keys and nonstandard constants. |
| Paths and external aliases | The same suite exercises root and evidence-root overlap, controlled membership, external aliases, expanded symlink traversal and retargeted dependencies. |
| Installed record and environment | The runtime-observation join, installed-record detachment and recheck tests separate environment, observations and retained authority. [Collector preflight](../../scripts/test_onesar_refmac_diagnostic.py) also checks conflicting environments and bad pins. |
| Saved fallback | [Collector tests](../../scripts/test_onesar_refmac.py) already reopen the corrected D1/M1 pair in F2. The final-leaf test now reopens both saved artifacts for replacement of either D0 or M0 and for a combined writer read/close failure. It uses the live writer receipts, checks bytes and lengths, compares complete exception payloads, verifies the manifest reference and checks each saved fault and admission flag. |

[#1044](https://github.com/CultureBotAI/protstruct_review/issues/1044)
concerns errors after a child returns. In the same collector suite,
`test_unexpected_audit_boundary_exception_persists_contextual_failure`
covers a raised audit. The staged-input tests include removing the staged
MTZ and comparing the saved pre/post checkpoints. The new
`test_reserved_json_symlink_survives_collector_fallback` places a symlink
at each final JSON name in separate fake runs. It checks the link and
sentinel, two alternate publications, their live receipts and the matching
failure context. The whole-root replacement test covers the limit of
parent fallback. Losing every admitted directory permits a memory-only
refusal and precludes a claim of durable publication.

[#1273](https://github.com/CultureBotAI/protstruct_review/issues/1273)
concerns the order of already observed errors. The [writer](../../scripts/onesar_refmac.py)
retains the primary readback failure, separate close error and earlier
post-link stat failure before interruptible cleanup. The namespace path
preserves its primary error as well. The partial-accounting, final-leaf
and `test_atomic_writer_readback_error_preserved_before_finalizer_interrupt`
fixtures check actual causes, conservative receipts and the cleanup
sink. [Interruption accounting](bounded_engineering_followups_2026-11-12.md)
distinguishes a preliminary receipt from later exception enrichment.
A second interruption can prevent durable publication. The original issue
requires retaining observed causes and avoiding destructive cleanup.

## PHENIX cache and call signatures

[#1017](https://github.com/CultureBotAI/protstruct_review/issues/1017)
asked for a successful hermetic path to the orchestration boundary.
In [the rerun suite](../../scripts/test_onesar_rerun.py),
`test_orchestration_with_real_cache_success_and_failure_retention` uses
the real cache and a fake runner to check placement, manifest consumption,
reconciliation and failure retention.
`test_in_process_measure_first_block_rfactors_with_source_backed_doubles_1017`
exercises vendor-facing calls and failures in extraction, model handling,
scaling and map export. Static helper checks cover the separate Python
3.9 boundary. These tests establish orchestration coverage. They cannot
certify behavior of a future vendor release.

Run the five linked test files separately with
`uv run --locked --extra benchmark -- python scripts/test_NAME.py` or
run the complete offline gate with
`uv run --locked --extra benchmark -- bash scripts/validate.sh`.

## Source records

The first offline replay detected the evaluator change in the Stage 3
source manifest. Regenerating both bundles in fresh directories updated
the evaluator size and digest and the dependent source and manifest
digests. Only the Stage 3 manifest and the Stage 4 source snapshot and
manifest required replacement. All other files compared byte for byte,
including the synthetic packets, numerical receipts and rendered figures.
The [prior commit](https://github.com/CultureBotAI/protstruct_review/tree/bd2dd5e38922dd2dc34d55398c69475fbbfc3a85)
retains the old source records. The Stage 4 builder requires the locked
slides extra for its SVG checks.

For [#2091](https://github.com/CultureBotAI/protstruct_review/issues/2091),
Stage 4 now checks its own reference selector before replaying a Stage 3
mapping. The P6-2 negative control changes the reference selector in both
copies of a valid pair and updates their dependent receipts. It still
requires the specific Stage 4 field error for both zero and minus one.
Regenerating the Stage 4 records again captured the changed consumer
size and digest. The other outputs remained identical.
