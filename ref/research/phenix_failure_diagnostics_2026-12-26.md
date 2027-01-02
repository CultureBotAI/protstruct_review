# PHENIX failure diagnostics, 2026-12-26

PR #2115 made the #1014 failure diagnostics independent of the partial checkpoint.
Issue #2116 concerns what those diagnostics say reached disk. At each diagnostics
write, `partial_evidence_status` and `completed_raw_stages` describe the last
partial file this invocation successfully promoted. They start at `null` and
`[]`. If diagnostics publication itself fails, the previous diagnostics file
still describes the state at its own write.

The #2116 comparison used seven focused tests from
`scripts/test_onesar_rerun.py` at `d2ed2f1`. Those tests produced the eight
assertion failures below with the worker from `ac17a39`. They reopened the
saved JSON, including the parent's `phenix_operation_failure.json`.

| Case | Failures | What the old diagnostics reported | What reached disk |
| --- | ---: | --- | --- |
| Final diagnostics promotion failed | 3 | Initial `running_partial_unverified` | The saved diagnostics were written before the first partial attempt in all three cases |
| First partial preparation or replacement failed | 2 | `failed_partial_unverified` | No partial file |
| Failure replacement failed after two saved stages | 1 | `failed_partial_unverified` | `running_partial_unverified` with `extract_xtal_data` and `xray_structure_snapshot_before` |
| Snapshot replacement and its failure retry both failed | 1 | `failed_partial_unverified` including `xray_structure_snapshot_before` | `running_partial_unverified` with only `extract_xtal_data` |
| Parent retained a preparation failure | 1 | `failed_partial_unverified` in the parent's diagnostics summary | No partial file |

All seven tests passed with the fix on Python 3.12.11. A successful failure
retry published the new snapshot stage and the failed status together. The
controls covered healthy completion, refusal of a preexisting partial, primary
exception identity, secondary failure order and control exceptions. The local
comparison logs are `.temp/issue-2116/red-final.log` and
`.temp/issue-2116/green-final.log`.

For #2134, the parent test requires the saved marker to report `failed` and
the injected `ValueError` at `parameter_validation`. Its sole secondary
failure must be the preparation `OSError` under
`failure_partial_evidence_checkpoint`, with the original message, partial
file path and `EIO`. Suppressing the final diagnostics write left the startup
record on disk. Its empty stages and null partial status passed the existing
checks. Its `running` status failed the new assertion.

The corrected PR #2115 description (#2135) attributes four skipped diagnostics
attempts to the initial #1014 reproducer. The warning checks came later.
