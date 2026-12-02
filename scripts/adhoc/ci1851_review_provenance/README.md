# CI scheduling review provenance

This directory preserves exact historical review sources, owned-local observations, PRIMARY orchestration sources and retained timing evidence. [source_history.json](source_history.json) is the authoritative file inventory and SHA-256 binding; its `current_entry_points` section separately pins the current executable sources. Historical archives preserve their recorded versions and are not portable or supported execution entry points.

| Kind | Retained file |
|---|---|
| Reproduction source | [7760-owned-reproductions.py.txt](archive/7760-owned-reproductions.py.txt) |
| Historical scheduler | [ci_scheduling_initial.py.txt](archive/ci_scheduling_initial.py.txt) |
| Original owned fixture | [owned_stale_original.py.txt](archive/owned_stale_original.py.txt) |
| Changed owned fixture | [owned_stale_current.py.txt](archive/owned_stale_current.py.txt) |
| Contextual PRIMARY QC source | [run-qc.py.txt](archive/run-qc.py.txt) |
| Contextual PRIMARY guarded-QC source | [run-qc-guarded.py.txt](archive/run-qc-guarded.py.txt) |
| Contextual PRIMARY preservation source | [check-preservation.py.txt](archive/check-preservation.py.txt) |
| Reproduction observations | [7760-owned-reproductions.json](results/7760-owned-reproductions.json) |
| CI job metadata | [7731-ci-final.json](baseline/7731-ci-final.json) |
| Ubuntu CI log | [7736-ubuntu-job.log](baseline/7736-ubuntu-job.log) |
| macOS CI log | [7736-macos-job.log](baseline/7736-macos-job.log) |

The historical scheduler SHA-256 is `290e9ed19f3a6fa27deecbedbb92f26891193fdc5edb39f68a67a21403e72e6d`. Raw bytecode and process artifacts remain in durable canonical-root orchestration evidence; this directory does not replace or discard them.

The contextual QC and preservation sources are adapted snapshots for PRIMARY's orchestration, not a new supported helper interface. The [first full-attempt result](results/7776-first-gate-result.json) records a failed gate, not overall acceptance. Its [interpreter receipt](results/7776-interpreter.json), [Stage 3 summary](results/7776-stage3-summary.json), [toolchain-guard failure log](results/7776-toolchain-failure.log) and process receipts preserve the observed attempt. Explicit slide, plot and bundle steps did not execute after that gate failure.

The additional timing/review lineage includes:

- [Recovered pre-#1855 scheduler](archive/ci_scheduling_pre1855.py.txt) and its [recovery receipt](results/7782-prior-helper-recovery.json); [pre-#1856 gate fixture](archive/test_ci_gate_scheduling_pre1856.py.txt).
- The [retained-timing calculation source](archive/7785-retained-timing-calculation.py.txt) and [calculated result](results/7785-retained-timing-calculation.json).
- Stage 3 process receipts for [discovery](results/7776-stage3-discovery-process.json), [A](results/7776-stage3-A-process.json), [B](results/7776-stage3-B-process.json), [C](results/7776-stage3-C-process.json) and [D](results/7776-stage3-D-process.json).
- The earlier local [validation log](baseline/7683-local-validate.log) and [interpreter receipt](baseline/7683-local-interpreter.json), alongside the CI baseline listed above.

The initial owned observations support two defensive findings: #1852 accepted a scheduled pass from valid stale bytecode while current direct source failed, and #1854 accepted incomplete or process-unbound receipts. #1853 began as a static cancellation finding. A later review filed #1855 for compilation-flag inheritance, corrected with `dont_inherit=True`. Fixes for #1852–#1855 passed focused regressions and fresh reviews.

The first full attempt then exposed #1856: the unchanged shell-safety guard rejected `bash -c` in a new gate-test fixture. Its bounded file-backed fixture correction passed the gate-fixture and unchanged toolchain tests, Ruff and fresh review. These scoped results do not turn the earlier failed full attempt into a pass; complete local validation and exact-head Ubuntu/macOS CI remain merge requirements.

The [7798 cancelled result](results/7798-cancelled-result.json), [owned stop procedure](archive/7808-stop-owned-qc.py.txt) and [stop verification](results/7809-owned-stop-verification.json) record a deliberate stop for the user's requested coverage expansion, with all 1,521 inputs unchanged. This is cancellation evidence, not a passing full-QC result.

Later corrections address #1857's fixture-controller process group, #1858's log hash and byte count, #1859's strict startup shapes, #1860's unsupported job-environment context usage and #1861's gate slide diagnostics. The [7830 reproduction results](results/7830-owned-reproductions.json), [reproduction source](archive/7830-owned-reproductions.py.txt) and [pre-#1858 helper](archive/ci_scheduling_pre1858.py.txt) preserve the earlier defects. The historical Task 7841 focused results were 17 scheduler, 13 gate and 23 workflow tests passing, plus Ruff. Fresh workflow review reported no findings; subsequent receipt review raised #1862 concerning the originally opened log handle and the later fingerprint. The Task 7850 correction retains that handle through measurement and checks device/inode identity; an owned negative control replaces the log while exiting zero. Final acceptance belongs in the PR record.

The [current matrix/Stage 4 recipe](archive/run-qc-matrix-stage4.py.txt) and its [guarded variant](archive/run-qc-matrix-stage4-guarded.py.txt) retain PRIMARY's fixed phase sequence. Earlier contextual QC recipes remain historical snapshots. These archives do not provide another supported wrapper.

Use the current repository entry points, not the archived sources:

```bash
uv run --locked --extra benchmark -- python scripts/test_ci_scheduling.py
uv run --locked --extra benchmark -- python scripts/test_ci_gate_scheduling.py
uv run --locked --extra benchmark -- python scripts/test_workflow_docs.py
uv run --locked --extra benchmark -- bash scripts/validate.sh
```

The [current helper documentation](../ci_scheduling_README.md) defines the supported CLI and receipt contract. Local standalone Stage 3 still executes four whole-class groups with at most two fresh execution processes active. In each fixed OS workflow, A/B/C/D instead run as four matrix jobs with `fail-fast: false` and independent retry boundaries. Each shard is partial; the required validate (OS) aggregate checks the dynamically discovered 37-method inventory for disjoint, exactly-once, skip-free execution, a successful remainder, and matching source/helper/checkout/OS/workflow/run evidence. `stage3 --group`, `stage3 --delegate`, `ci-remainder` and `ci-aggregate` are fixed CI interfaces for partial work and aggregation, not a generic execution framework. The helper-class canary remains explicitly partial. PRIMARY owns execution and validation.

The remainder job probes exactly three existing plot-render methods and one bundle integration method in the benchmark-only environment, requiring genuine Matplotlib absence and the expected skips. It then installs the locked slides extra and runs one complete required-render gate owning all 14 plot and 18 bundle methods once. Later full Stage 4 repeats are removed. Clean CI previously skipped those four render methods in the benchmark gate; duplicate full rendering applied to local environments already provisioned with Matplotlib. Per-method Stage 3/4 timings, suite/process/parent timings and the fixture/framework residual keep separate measurement boundaries. Artifacts upload after failures as well as successes, including separate gate and explicit legacy-slide diagnostics.

Subsequent independent review identified #1863: console forwarding reopened rejected log aliases. The correction forwards the verified byte snapshot, preserves nonzero-exit diagnostics, and adds owned FIFO and harmless-symlink negative controls. The [pre-#1863 helper](archive/ci_scheduling_pre1863.py.txt), [test source](archive/test_ci_scheduling_pre1863.py.txt) and [recovery receipt](results/7873-pre1863-recovery.json) retain reconstruction through documented reverse edits with matching known whole-file SHA-256 values. The [7858 cancelled result](results/7858-cancelled-result.json) records that the required gate was deliberately stopped after 341.019858917 seconds; the absence probes had already passed, and full acceptance had not been reached. The [stop verification](results/7867-owned-stop-verification.json) records all 1,536 frozen inputs unchanged. These records append earlier evidence and do not claim a passing full gate or new CI acceptance.

An independent audit of retained real CI artifacts found #1869: the helper reported a `python3` executable path while the workflow's timed payload used `python`. The collector now binds the workflow's fixed `ROOT/.venv/bin/python` payload and retains strict exact-argv checking. The owned tiny aggregate fixture exercises distinct helper/payload paths and a coherent wrong-argv negative; this correction adds no interface or acceptance bypass.

Full-gate attempt 7941 was deliberately stopped after 131.827550958 seconds ([result](results/7941-cancelled-result.json), [child-process receipt](results/7941-cancelled-process.json)); it is not a pass. The retained [stop source](archive/7945-stop-owned-qc.py.txt) and [request](results/7945-owned-stop-request.json), followed by the [verification source](archive/7947-verify-owned-stop.py.txt) and [verification result](results/7947-owned-stop-verification.json), record 1,552 unchanged inputs, the child's process group absent and the link restored. These exact archives remain historical evidence, not supported execution entry points.

See the [timing and review note](../../../ref/research/ci_validation_scheduling_2026-12-01.md) for baseline attribution, first-attempt history and the limits of the performance claims. Later full-QC and CI acceptance belongs in the PR record. No additional wrapper or helper framework is provided here.

The [8003 historical driver](archive/8003-nested-cancellation/8003-nested-cancel-repro.py.txt), [result](archive/8003-nested-cancellation/result.json), and [helper snapshot](archive/8003-nested-cancellation/ci_scheduling.py.source) preserve the fresh #1870 reproduction against `3ab61e4`: the outer supervisor exited after 5.077870708 seconds while the leaf process group remained alive. The driver subsequently verified absence of all freshly owned groups and an unchanged helper source. Exit 0 records a safely completed reproduction, not a product pass. These sources are historical artifacts, not a portable CLI; this record makes no claim about a final fix or QC.

Independent reviews identified #1871; the archived [helper](archive/8011-registration-publication/ci_scheduling.py.source), [regression source](archive/8011-registration-publication/test_ci_nested_ownership.py.source), and [red log](archive/8011-registration-publication/red.log) preserve its reproduction. The child actually read `{`, and the valid registration record was completed 150 ms later. The regression failed as expected in 0.283 seconds with `JSONDecodeError`; owned-group absence and the sentinel check were verified. This archival reproduction is not a QC pass.
