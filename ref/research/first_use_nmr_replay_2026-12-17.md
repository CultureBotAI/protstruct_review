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

A read-only review by Claude Fable 5.2 at `xhigh` on 2026-12-18 covered the diff through
`153b4d7`. It identified one inaccurate label and two test gaps.

- [2057](https://github.com/CultureBotAI/protstruct_review/issues/2057) — Unequal lists,
  strings or numbers supplied as both results now receive a generic refusal when their
  JSON types match. A type change or a change to object keys still identifies structure.
- [2058](https://github.com/CultureBotAI/protstruct_review/issues/2058) — Tests now cover
  the retained field inventory and the priority of neighboring diagnostic categories.
  An isolated mutation misspelling the count field `n_ca` failed the new check.
- [2059](https://github.com/CultureBotAI/protstruct_review/issues/2059) — CLI checks now
  cover excessive decoder depth, a top-level list and a missing file. Removing the depth
  handler from an isolated copy reproduced an uncaught recursion error.

The follow-up review at `7ce46cb` confirmed the nine fixes. It also prompted three
additional checks.

- [2060](https://github.com/CultureBotAI/protstruct_review/issues/2060) — The deep JSON
  control first verifies that the decoder raises a recursion error, separately from the
  refusal of a decoded list.
- [2061](https://github.com/CultureBotAI/protstruct_review/issues/2061) — The in-memory
  comparison now exercises equal and unequal values beyond the Python recursion limit.
- [2062](https://github.com/CultureBotAI/protstruct_review/issues/2062) — A shallow copy
  followed by the existing timestamp removal keeps the original pair diagnostic for a
  malformed list. The mapping comprehension produced an unrecognized attribute error.

The focused tests in [test_assess_pair.py](../../scripts/test_assess_pair.py) use synthetic
differences and temporary copies. The adjacent floating-point value test proves that the
verifier still rejects a one-step difference. It cannot explain the historical failure.
