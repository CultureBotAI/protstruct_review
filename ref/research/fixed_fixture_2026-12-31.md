# What the intermittent validation failure tells us

The two incidents in #2188 remain unexplained. M5 passed all 200 suite repetitions with the original fixture and all 200 with the corrected fixture. These observations cannot show a reduction in the failure rate. The earlier M5 incident reported a failed original fit during an alternate solver failure test. In [the hosted incident](https://github.com/CultureBotAI/protstruct_review/actions/runs/52894740203/job/163755068239), the repeat invocation returned an unexpected exit code. The available trace does not establish a common cause.

## What changed

The synthetic bundle had an internal inconsistency. It generated amplitudes with a solvent contribution, then zeroed the saved mask below 3 Å. It also forced one work observation to zero while retaining its nonzero factors. The updated fixture applies the cutoff and sets both factors to zero at (3, 0, 0) before computing amplitudes. A scalar forward calculation now generates the data. The test checks exact agreement with the vectorized prediction after conversion to MTZ single precision.

The reverse order, zero work amplitude, free code zero, free-only perturbation, constrained boundary test and exact repeat assertions remain. Unexpected exits or failure stages now expose the stage, error and original versus target parameters in the test failure. Two deliberate baseline mismatches check that explanation. The optional stress runner records failed invocations before the temporary directories disappear. No evaluator code, solver setting, real input or published tolerance changed.

The historical control replaced only the fixture builder with the copy from the previous main commit. The validation run completed, then the new forward-amplitude assertion failed as expected. This reproduces the fixture defect. It leaves the cause of the earlier intermittent failures open.

## Reproduction

Follow the [registered plan](fixed_fixture_plan_2026-12-31.md) with the locked Python 3.12 benchmark environment. On M5 each version ran once, then 199 times in a second process. Each iteration used fresh test objects in the same interpreter. The registered comparison used nine tests on the original fixture and ten on the first revision. The diagnostics checks brought the suite to eleven tests and the residual control brought it to twelve. Test results across these repeated calls may be correlated.

Use a fresh output directory for each version. To repeat the original screen, use a separate worktree at `824c9580b186105e9681ee5e2ab1105cfa6e9df9` with copies of the runner and `fixed_fixture_diagnostics_2026_12_31.py` from this change in its scripts/adhoc directory. The pinned control below runs from the updated checkout and needs that historical commit locally. It rejects any other input digest before loading the test module.

```sh
P=.venv/bin/python
R=scripts/adhoc/repeat_fixed_validation_2026_12_31.py
"$P" "$R" --count 1 --output "$D/one.jsonl" --plan
"$P" "$R" --count 1 --output "$D/one.jsonl"
jq -e '.passed and .iteration == 1 and .tests > 0' "$D/one.jsonl"
"$P" "$R" --count 199 --output "$D/rest.jsonl"
jq -s 'group_by(.fixture_sha256) | map([length, .[0].tests, ([.[] | select(.passed == false)] | length)])' "$D/one.jsonl" "$D/rest.jsonl"
git show 824c9580b186105e9681ee5e2ab1105cfa6e9df9:scripts/test_fixed_validation.py | "$P" "$R" --check-guard
```

The runner returns a nonzero exit if any iteration fails. Keep its JSONL files for diagnosis. On another incident, compare the reported stage, target and recovered parameters before deciding whether the scientific solver needs a separate investigation.

## Review and recheck

The first review of #2195 found that failed subtests bypassed the failure recorder (#2197) and that assertion messages disappeared from the saved events (#2198). Several intentionally failing calls also accepted the right exit code at the wrong stage until a later assertion (#2199). The path-redaction assertion had never received an error containing a path (#2200).

The runner now captures failing subtests, assertion text and the original stage before cleanup. A malformed diagnostic file is marked unreadable. The test names the intended failure stage and injects a mask failure containing the temporary directory. The guard command also checks that both an ordinary assertion and a failing subtest survive cleanup with the path redacted. The existing-output check still reads the original completed report because the second invocation must preserve it.

The second review found that a malformed diagnostic could obscure an intact report (#2201) and a pre-checkpoint failure could hide the driver's error (#2202). The test and runner now read each file independently. The failure message includes redacted standard error. The controls cover the missing output directory, failed preflight, damaged diagnostics with an intact report and missing report with intact diagnostics.

A further review found that the controls would accept empty fitted parameters (#2203) and that the preflight stderr example never included a real path (#2204). The controls now verify both parameter vectors and the expected stage. Moving the synthetic input triggers a path-bearing preflight error. Its message must include the replacement text and omit the real directory.

Each of the three review revisions passed a separate 200-iteration confirmation on M5. These additional checks fall outside the registered comparison and provide no evidence about the original incident's cause. Leave #2188 open for the next occurrence.

## Hosted macOS residual check

A [later macOS run](https://github.com/CultureBotAI/protstruct_review/actions/runs/53097044012/job/164421277507) failed at a different assertion (#2205). The test compared the objective with a second evaluation of the forward model. Thirteen of 40 residuals differed, with a maximum absolute difference of 1.78 × 10⁻¹⁵. The log establishes where this comparison failed. It does not explain the two earlier incidents in #2188.

For each of the three alternate fits the test now checks the parameters, spacings and factors passed to the forward model, captures its prediction and verifies the subtraction against the saved work amplitudes. All those comparisons remain exact. The control rejects both a wrong mask and a residual shifted by one floating-point step. The independent fixture calculation, precision check and exact repeat checks remain in place.

One M5 run of the twelve tests produced a complete passing record. The next 199 iterations also passed. This additional check falls outside the registered comparison.

## A separate holdout failure

The macOS [first attempt](https://github.com/CultureBotAI/protstruct_review/actions/runs/53106985138/job/164452273877) and [retry](https://github.com/CultureBotAI/protstruct_review/actions/runs/53106985138/job/164467130575) stopped in the unchanged [fixed-population test](../../scripts/test_fixed_population.py) at the comparison of fitted parameters (#2206). The original fit had identical parameter values in both logs. After changing five free and two withheld observations, the second fit differed from the first on each attempt and differed across attempts. Neither log captured the inputs at the solver boundary.

The test now reconstructs the expected 38 work rows directly from the fixture. It checks the shape, type and bytes of amplitudes, spacings and both factor arrays before each call to the real solver. It also checks that each evaluation reports the parameters of its one fit. Separate assertions compare the original with an unchanged repeat and with the perturbed run. They still require exact parameters, prediction hashes and work metrics. Changing one work amplitude must change the fit.

M5 passed the original targeted test and the instrumented version. These checks cannot diagnose the earlier runner environment. Keep #2206 open for evidence from a recurrence. The additional observations concern a synthetic candidate test. They establish no PHENIX behavior and make no change to the candidate or its withholding challenge.

## Diagnostic paths

The review in #2207 identified a failure when JSON escaped part of a fixture path before the runner tried to replace it. A probe using an accented letter, a double quote and a backslash reproduced the problem on M5. The runner now redacts decoded fields before writing the record. The guard checks decoded strings after a JSON round trip and verifies both the failure text and the fitted vectors. It passed, as did one iteration and a further 199 iterations of the twelve fixed-validation tests with the updated recorder. Only the deliberate failures exercise redaction.

## Solver replay and thread settings

A [macOS replay](https://github.com/CultureBotAI/protstruct_review/actions/runs/53118943496/job/164489573947) failed while comparing the 20 work fits before and after a change to the free amplitudes (#2208). The first attempt differed and the log truncated the rest of the comparison. The test now captures the ordered work indices and the type, shape and bytes of the four work arrays before either solver starts. It compares each attempt separately and keeps exact equality for the complete records and consensus.

The [solver protocol](solver_stability_plan_2026-12-28.md) calls for four thread limits at process launch. The scheduler now sets and records those limits before starting each of the three synthetic fit suites. The replay test still patches its environment during setup, after importing the numerical libraries (#2210). That patch lets the test exercise the driver's context checks. A passing direct test cannot establish which values the libraries saw at startup. For direct runs, use the same launch context for each script.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 \
    uv run --locked --extra benchmark -- python scripts/test_solver_stability.py
```

On M5 the scheduler control started with each value set to three. Only the three named test children received ones. The parent and an unrelated child kept threes. The scheduled solver suite passed all twelve tests and recorded the four overrides. The scheduled fixed-validation and fixed-population suites passed twelve and four tests respectively, with the same overrides. The settings constrain the requested environment. They do not measure library thread counts or establish the cause of any prior difference. Keep #2208 open.

In a [subsequent macOS run](https://github.com/CultureBotAI/protstruct_review/actions/runs/53135474748/job/164541219311), the work keys and the four arrays matched at construction. Attempts 2, 8, 9, 10, 11, 12, 18 and 19 differed, as did the consensus record. These zero-based indices include both solvers. The assertions reached the consensus comparison after both runs completed successfully. The thread settings alone did not prevent the discrepancy. The log truncated all nine differences, so the full numerical differences remain unknown. The replay test now prints the full differences (#2209). Exact comparisons remain in force.

A separate control reproduced the quoted-path failure in the direct test message (#2211). It moves the synthetic bundle under a directory containing a backslash and triggers an actual missing-file error. The direct assertion and the saved event now share the path redactor. The control passed on M5. The twelve fixed-validation tests also passed one run and a further 199 iterations after this change.

## Follow-up checks

An apostrophe in a directory name can acquire an extra escape inside a quoted JSON string. The new probe reproduced this case (#2212). The redactor now checks the longer quoted spellings before the literal path. The controls exercise apostrophes, a trailing backslash and combinations of quotes, backslashes and non-ASCII characters.

In [another macOS run](https://github.com/CultureBotAI/protstruct_review/actions/runs/53145869225/job/164573795777), the original fit differed from the new synthetic receipt after the exact report comparisons passed (#2213). The logged solvent B values were 24.00000913041962 and 24.000009130398738. The test now compares the type, shape and bytes of all four input arrays at both fit calls. A mismatch in those inputs or fitted parameters reports the NumPy and SciPy versions, strides and offsets modulo 64. The earlier trace cannot establish whether layout mattered. Keep #2213 open. On M5 the updated twelve tests passed the initial run and all 199 remaining iterations.

Two controls reproduced the remaining diagnostic failures. A file error can include a quoted path that is then embedded in JSON and quoted again by an assertion (#2214). The redactor handles up to those three layers for the fixture directory. It is specific to these synthetic messages. An early rejection of the original fit used to bypass the input comparison (#2215). The guard now changes the returned scale on the second fit and requires the rejection to retain the stage, parameters, input comparison and environment details. When both snapshots are available the message says whether their values match. The M5 controls passed. The twelve tests also passed one run and 199 subsequent iterations on M5.
