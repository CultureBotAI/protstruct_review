# First-use NMR replay review, 2026-12-17

The [Ubuntu failure](https://github.com/CultureBotAI/protstruct_review/actions/runs/50056426375/job/154315720075)
and [successful retry](https://github.com/CultureBotAI/protstruct_review/actions/runs/50056426375/job/154357179273)
used the same checkout, runner image and recorded Python, Biotite, NumPy and SciPy versions.
The failed suite recorded a generic NMR refusal. Its archive cannot identify the differing
field. The new diagnostic reports a fixed category if the failure recurs. The original
measurement, input, method and lockfile are unchanged.

An independent review of [PR 2046](https://github.com/CultureBotAI/protstruct_review/pull/2046)
at `c51f306` identified three cases. The regression tests reproduced each on that revision.

- [2047](https://github.com/CultureBotAI/protstruct_review/issues/2047) — Python accepted
  booleans as numeric counts, summaries and raw entries. The comparison now distinguishes
  booleans from numbers throughout the observation. Numeric equality remains exact.
- [2048](https://github.com/CultureBotAI/protstruct_review/issues/2048) — Truncated JSON and
  invalid UTF-8 exposed decoder details in the CLI. The reader now returns a fixed structure
  refusal and preserves operating system errors for separate classification.
- [2049](https://github.com/CultureBotAI/protstruct_review/issues/2049) — An unknown field
  difference was attributed to identical missing or null results. Those cases now receive
  the generic NMR refusal.

The next review reproduced three further cases on `0dd47ff` in the same PR.

- [2050](https://github.com/CultureBotAI/protstruct_review/issues/2050) — The decoder accepted
  bare nonstandard constants in the timestamp. It now rejects them before excluding that field.
- [2051](https://github.com/CultureBotAI/protstruct_review/issues/2051) — Deeply nested arrays
  exhausted the call stack during a copy. The verifier now omits the timestamp with a shallow
  copy and compares nested values iteratively.
- [2052](https://github.com/CultureBotAI/protstruct_review/issues/2052) — Unequal scalars of
  the same JSON type in place of a vector now receive the generic refusal. The vector diagnostic
  distinguishes changes in type or length from changes in entries.

The focused tests in [test_assess_pair.py](../../scripts/test_assess_pair.py) use synthetic
differences and temporary copies. The adjacent floating-point value test proves that the
verifier still rejects a one-step difference. It cannot explain the historical failure.
