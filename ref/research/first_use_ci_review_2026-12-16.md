# First-use CLI diagnostics review, 16 December 2026

[Issue #2038](https://github.com/CultureBotAI/protstruct_review/issues/2038)
followed an Ubuntu failure on PR #2034. The uploaded test log pointed to a file
that disappeared with the runner. The same revision passed on retry, leaving
the cause of that failure unknown.

The first read-only review of [PR #2039](https://github.com/CultureBotAI/protstruct_review/pull/2039)
found a second disclosure path in the regression test itself
([#2040](https://github.com/CultureBotAI/protstruct_review/issues/2040)).
If the child returned code 2 for an unexpected reason, the test could hand all
of stderr to `unittest.assertIn`. Its failure message reproduced the supplied
text. A synthetic private marker reproduced this failure before the fix.

The revised assertion checks the last 4 KiB for a marker and gives the test
runner only a Boolean and a fixed explanation. A regression test forces the
unexpected error and checks that the assertion fails for the intended reason
without disclosing the synthetic text.

## Reproduce the checks

```sh
uv run --locked --extra benchmark -- python scripts/test_assess_pair.py FirstUseContractTests
```

The controlled refusal runs the real `--verify` child against an existing
directory. The test substitutes successful returns for its two predecessors.
Check the platform's remainder artifact at `gate/primary-test_assess_pair/output.log`
for the expected refusal with step `contract4`, code `2` and cause `EEXIST`.
The ordinary success test runs all three children in the locked Python 3.12
environment. These checks establish how failures are reported. They cannot
recover the original runner's stderr.

## Follow-up review of the published revision

The independent review found three more cases. The focused tests reproduced
each one before the fix.

- **#2041.** A Biotite structure import failure produces a fixed T17 exit
  message. The classifier now recognizes that message and reports a dependency
  import failure. The test forces the import to fail and checks that adding
  private text makes the message ineligible.
- **#2042.** Python's verbose and memory allocator diagnostics can push the
  refusal out of the bounded stderr sample. The canary removes
  `PYTHONVERBOSE` and `PYTHONMALLOCSTATS` from the child environment.
  The controlled refusal runs with each setting enabled in the parent.
- **#2043.** A receipt write could mask the child failure on a full disk.
  The canary now constructs the failure summary before trying to save it.
  An injected `ENOSPC` test checks that the summary retains the child error
  and names the receipt write failure. A separate test checks that a write
  error after a successful child still stops the canary.

A second review found that an ASCII override in the parent escaped the
em dash in the T17 message (#2044). The real refusal test reproduced the
encoding mismatch using a marker with the same punctuation. The child now
writes UTF-8, matching the classifier. The parent keeps its original setting.
