# First-row verification source — 2026-12-12

These are the exact helper bytes, input matrix and successful receipt from the
single-row canary, before expansion to the other cases. The source copy is an
archive, not a second supported command. It was preserved after the recorded
verification; this copy alone is not evidence of chronology.

At 04:21:51 UTC the active helper at
`scripts/adhoc/check_retained_case_evaluators_2026_12_12.py` was invoked with:

```bash
uv run --locked --offline --extra benchmark -- python scripts/adhoc/check_retained_case_evaluators_2026_12_12.py
```

Its output is `verification.json`; the consumed input is `matrix.json`.
The source copy is `check_retained_case_evaluators_2026_12_12.py.source`.
The input names the immutable three source records and four model/MTZ files
that were checked. Native execution, a new MTZ audit and scientific admission
all remain false; the actual retention finding stays `not_preserved`.

The first-row positive passed before expansion. Twelve focused regressions
also passed, including wrong case/stage, swapped data roles, same-count HKL
replacement, altered counts/columns, boolean substitution and claim/readiness
promotion. The exact twelve-test source is retained as
`test_retained_case_evaluator_qualification.py.source` (SHA-256
`1bb1fb715fe81d35fb06169434b4d587816768cc6acc7cd5ec578a5dbb1bb4e0`),
with its original output in `test-output.txt` (SHA-256
`801524188e3685c494b3302dea7d76f2ce5465f79ea7636b33023966f00965f1`).
Its original invocation, using the then-active verifier and one-row matrix,
was:

```bash
uv run --locked --offline --extra benchmark -- python scripts/test_retained_case_evaluator_qualification.py
```

The historical test source and output were preserved retrospectively after
review finding [#1984](https://github.com/CultureBotAI/protstruct_review/issues/1984),
without rerunning the twelve-test result. These inert source copies document
the earlier inputs; they are not additional supported entry points. Original
execution receipts remain in canonical Task 8465 evidence. Later matrix
verification uses the active helper and expanded tests; the historical input,
output and sources above are not rewritten to match later source.
