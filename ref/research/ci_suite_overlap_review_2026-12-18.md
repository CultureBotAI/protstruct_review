# Validation scheduler review, 2026-12-18

[PR 2054](https://github.com/CultureBotAI/protstruct_review/pull/2054) changes when tests run.
The local gate retains the existing Stage 3 class assignments. The hosted schedule moves
two methods to job A and repeats their class setup in that job. This trades extra setup work
for a shorter wait on job B. The assignment is part of the receipt fingerprint.

The read-only review of `58a9de7` found two problems.

- [2055](https://github.com/CultureBotAI/protstruct_review/issues/2055) — A failed worker
  left the queue running. In the disposable fixture, the last suite created a receipt after
  the early failure. The outer scheduler now checks completed workers before filling either
  slot and reaps the other worker on failure. Its timing record separates failures,
  interruptions and work that never started. A failed schedule cannot establish coverage.
- [2056](https://github.com/CultureBotAI/protstruct_review/issues/2056) — Counting progress
  lines missed a serial scheduling regression. An isolated copy with one worker finished
  its first suite before announcing the second. The new assertion catches that ordering.
  The scheduling call and timing record now use the same worker limit.

The [gate fixture](../../scripts/test_ci_gate_scheduling.py) exercises both scheduling modes,
mandatory rendering with a small fixture, delegated discovery, early failure and a failure
near the end of the queue. The full validation run checks the real suites. For performance
comparisons, time the complete command on the same tree with and without
`PROTSTRUCT_SUITE_WORKERS=1`. Compare the inventories and terminal outcomes before
interpreting elapsed times. Runner acquisition and retries add separate delays on GitHub.
