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

## Follow-up review, 2026-12-19

AGY Gemini Neon reviewed `7af0ce2` at xhigh. The review raised five issues.

- [2064](https://github.com/CultureBotAI/protstruct_review/issues/2064) questioned whether
  the parallel launcher kept the pull request head. The parser reads
  `PROTSTRUCT_CI_PR_HEAD_SHA` for every public mode. All 143 primary and diagnostic
  summaries on each hosted platform carried the correct head. The fixture now checks
  the value in serial, parallel and delegated runs.
- [2065](https://github.com/CultureBotAI/protstruct_review/issues/2065) reproduced a lost
  discovery record when a peer failed and discovery ignored TERM. Equal deadlines let
  the parent kill the launcher before it could reap the child. The parent now allows
  time for the launcher to stop and reap up to two children in sequence.
- [2066](https://github.com/CultureBotAI/protstruct_review/issues/2066) reproduced a
  misclassified exit while the scheduler recorded another failure. The scheduler
  counts a peer as interrupted only when cleanup signals a live launcher.
- [2067](https://github.com/CultureBotAI/protstruct_review/issues/2067) covers a partial
  checkout. An explicit inventory check reports missing suites before Bash 3.2
  expands an empty array under `nounset`.
- [2068](https://github.com/CultureBotAI/protstruct_review/issues/2068) identified gaps
  in the fixture. The failing suite waits until discovery has installed its TERM
  handler. The test checks the child's PID, signal and reaping record.

The next read-only pass on `cc4a219` found two more cleanup cases.
[2069](https://github.com/CultureBotAI/protstruct_review/issues/2069) reproduced a lost
child record on external cancellation. The longer grace period now applies whenever a
live suite launcher must shut down, including on signals and exceptions.
[2070](https://github.com/CultureBotAI/protstruct_review/issues/2070) covered a group
that disappears between the probe and the signal. The scheduler records a group signal
after the call succeeds, checks the leader again and validates successful exits even
if cancellation began during shutdown.
