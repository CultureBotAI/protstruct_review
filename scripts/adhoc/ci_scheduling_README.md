# CI execution receipts

`ci_scheduling.py` is a standard-library helper for the Stage 3 bundle suite,
Stage 4 method receipts, the fixed five-lane CI aggregate, and timing individual
existing suite commands. It does not install dependencies,
change scientific fixtures, or replace the standalone
`scripts/test_phenix_stage3_bundle.py` entry point. Prepare the locked benchmark
environment once before invoking it. Each invocation requires a new output
directory; existing destinations are rejected, including failed-run destinations
and existing or dangling symlink aliases at the destination.
Keep retained runs under the repository's `.temp/` or orchestration evidence root.

## Stage 3

Run the small helper-class canary before the full scheduled suite:

```bash
.venv/bin/python scripts/adhoc/ci_scheduling.py stage3 \
  --canary --output-dir .temp/ci-receipts/helper-canary-001
```

This loads the complete existing module and executes the three discovered methods
of `TestPrimaryRefinerWithinTierIndexHelper`. Its summary says
`coverage_mode: helper-canary` and `full_coverage: false`, even when `success` is
true. It cannot substitute for the full run:

```bash
.venv/bin/python scripts/adhoc/ci_scheduling.py stage3 \
  --workers 2 --output-dir .temp/ci-receipts/stage3-001
```

The default is full coverage and two workers; `--workers 1` is also supported.
A fresh discovery interpreter compiles the verified source-byte snapshot into
the complete canonical `test_phenix_stage3_bundle` module. It registers that module
before execution and preserves normal file, spec, loader, and package metadata.
It never executes the test module through its bytecode cache and does not delete
or rewrite that cache. Imports performed by the module retain their normal behavior.
The coordinator then assigns every discovered
ID exactly once using whole classes:

| Group | Classes |
| --- | --- |
| A | `TestStage3NeutralSourcePool`, `TestPrimaryRefinerWithinTierIndexHelper`, `TestPackagedDedupByteCarrierCodec` |
| B | `TestStage3SourceContractAssemblies` |
| C | `TestStage3HumanIntegrationAndBundlePackaging`, `TestRetainedEvaluatorReplayAndDiskControls`, `TestReadonlyCheckerInventoryAndSymlinkImmutability` |
| D | `TestStage3SourceCacheAndDependencyPins` |

Every group uses a fresh interpreter, with at most two execution children active.
This limit applies to a local full invocation. CI uses four actual matrix jobs,
each selecting one group and launching one execution child:

```bash
.venv/bin/python scripts/adhoc/ci_scheduling.py stage3 \
  --group A --output-dir .temp/ci-receipts/stage3-A-001
```

`--group`, `--canary`, and `--delegate` are mutually exclusive. A successful group
receipt has `coverage_mode: group` and `full_coverage: false`. The fixed A/B/C/D
assignments always undergo complete discovery checks, including when selecting
only one group. `stage3 --delegate` performs discovery and validates assignments
without executing any methods; its receipt has `coverage_mode: delegated` and
`full_coverage: false`. This public mode requires `GITHUB_ACTIONS=true`, the
`remainder` job, and complete supported reported CI identity. The ordinary
standalone gate continues to use the full local schedule.

Discovery finishes before execution starts. Workers load all module definitions
and preserve unittest's discovered class/method order within their assignment.
Group D therefore has its own interpreter without warming its product imports
in the coordinator. The coordinator imports only standard-library modules.

Full coverage is computed from discovery, rather than a literal method count.
Missing, duplicate, or unknown class assignments fail. Every worker rediscovers
the complete module and must match the initial discovery. A newly added class
requires an explicit assignment. A newly added method in an assigned class joins
that class's assignment. Canary mode still checks the full class assignment map
and requires exactly three methods in the selected helper class.

## Outcomes and retained evidence

The invocation root contains `started.json` and `summary.json`. The discovery and
each selected group have their own directory with:

- `request.json`: exact identity, assignment, and skip policy;
- `started.json`: an explicitly incomplete startup record;
- `output.log`: captured stdout and stderr;
- `process-started.json`: the registered owned PID/group, exact command, and run
  identity, explicitly marked incomplete;
- `process.json`: run/partition identity, exact command, PID, completion and
  cancellation status, observed subprocess exit, cleanup scope and custody,
  cleanup evidence, and wall time;
- `receipt.json`: the child's completion, identities, discovered IDs, outcomes,
  and timings, when the child reached receipt writing.

The collector requires a complete process observation bound to the expected
run/partition and exact command, finite nonnegative wall time, successful exit,
verified cleanup, a complete matching child receipt,
exact started/terminal IDs in discovery order, and permitted outcomes. Missing,
stale, malformed, or incomplete evidence fails. A method has one terminal record
and a list of outcome events, so a body error plus teardown error remains one
method with two errors. Subtest results are recorded separately. No successes are
inferred from missing callbacks. Import and loader errors, setup failures,
class/module fixture skips, class cleanup errors, expected failures, unexpected
successes, and subtest failures all fail coverage. Stage 3 rejects method skips.
For Stage 3, only private synthetic controls can explicitly permit method skips; that policy
never permits class/module fixture skips.

After independently owned writers have finished, the parent retains the original output handle
through hashing and its file identity check, then closes it. Relocated collection
continues to check byte hashes without imposing an original-inode constraint.
`process.json` records `output_log_sha256`, exact `output_log_bytes`, and
`output_log_error: null`. The measurement accepts only a regular file and checks
that its identity, size, and modification metadata remain stable while hashing.
Both local collection and collection after artifact download recompute the digest
and byte count. Missing logs, symlink aliases, truncation, same-length replacement,
and malformed digest/count fields fail. A failed cleanup, close, or measurement
retains an incomplete process record with null digest/count and a nonnull
`output_log_error`; it cannot become a successful receipt. Process wall time
includes this final integrity measurement.

Nested helpers inside the CI remainder retain the gate command's process group.
Their `cleanup_scope: inherited_group` records successful direct-child reaping,
`cleanup.status: direct_child_reaped`, and `group_absent_verified: false`.
An inherited record never independently establishes group cleanup. Its fresh
custody binding names the original owner directory, complete owner identity,
owner PID, process group, and nonce; nested method/command identities also pin
that binding's digest. Its log measurement is provisional while the ancestor
group remains active. Reading is bounded by the initial file size, followed by
the regular-file, identity, size, and modification checks, so a surviving writer
cannot extend a read indefinitely. Collection rechecks the digest after admitting
the independently completed owner's cleanup proof.

Startup records are checked against their exact incomplete shapes, separately
from final receipts. A child's `started.json` contains only its identity and
`complete: false`; its process-registration record has the fixed identity, argv,
PID/group, and `complete: false` fields. Stage 3, Stage 4, remainder, and aggregate
roots retain their original false success/coverage markers and initial empty
collections, together with the mode-specific initial fields. Missing markers,
true markers, numeric substitutes for booleans, and added contradictory fields
fail. Thin command startup records deliberately retain their existing two-field
identity-and-metadata shape. Producers check their startup records before
reporting success, and downloaded-artifact collection checks them again.

SIGTERM and SIGINT fail the invocation. Temporary handlers record pending
termination rather than raising between process creation and ownership
registration. The launcher checks that request after registration and at bounded
poll points, keeps the handlers installed through cleanup, and restores the
previous handlers afterward. Each independently created job session is a cleanup
boundary. Before launching application children, a nested helper verifies the
private inherited custody context against the owner's fresh startup registration
and its actual current process group. A bounded registration wait handles a child
starting before its parent's registration write. Stale, finalized, malformed,
or wrong-group contexts fail; they never silently become standalone invocations.
Nested launches use `start_new_session=False`, preserve custody, and may signal
only their own direct children. Only the original owner may call `killpg`.
Consequently, outer escalation reaches nested supervisors and both of their
workers even when an inner supervisor exits prematurely or is killed before
finishing its own cleanup. No additional outer grace period is required.

On POSIX, independent cleanup probes the owned group independently of the leader's exit,
sends TERM, allows five seconds, and sends KILL to a remaining group even when
the leader has already exited. Leader reaping and group-absence verification have
separate bounded waits. Permission failures and a group still present afterward
remain unresolved failures; the helper does not distinguish running descendants
from unreaped zombies when group existence persists. Other platforms can verify
direct-child reaping only. SIGKILL cannot be handled. Already written logs,
requests, startup records, and receipts are retained. No process-name search or
signalling of unrelated groups occurs.

`import_seconds` and `loader_seconds` describe child module compilation/execution
and unittest loading.
Each terminal records `lifecycle_seconds`, including method setup, teardown, and
cleanup. `suite_seconds` covers the runner. The difference between that duration
and summed method lifecycles is honestly named
`fixture_and_framework_residual_seconds`: it includes class/module fixtures and
runner overhead and is **not** a per-class setup measurement. `process.json`
contains process wall time including bounded cleanup; the full summary also
records parent makespan.
These values have different boundaries and must not be summed as independent
costs. Scheduling alone does not establish a speedup or balanced groups.

Identity includes a unique run ID, source path and SHA-256 of the test module,
the helper SHA-256,
partition-map hash, coverage mode, skip policy, platform, and Python executable.
The source and helper are checked before child execution, after child execution,
and after collection.
Metadata also pins the exact gate, Stage 3, both Stage 4, and legacy slide-test
source files. These hashes do not cover the entire dependency tree. Preserve
the checkout while a run is active. Metadata records Python and installed
distribution versions through standard-library metadata without importing the
products. `reported_ci` contains only these explicitly whitelisted environment
values when present: `GITHUB_WORKFLOW`, `GITHUB_RUN_ID`, `GITHUB_RUN_ATTEMPT`,
`GITHUB_JOB`, and `GITHUB_EVENT_NAME`. These are reported workflow identity, not
independently authenticated metadata. No unrelated environment values are recorded.
The process environment overrides used by the remainder command and the two
reported aggregate dependency outcomes are recorded separately. Metadata retains
the producer repository/interpreter paths and actual OS; cross-job comparisons
do not mistake machine-specific paths or detailed platform versions for shared
checkout identity.

The helper independently reads the checkout's `git rev-parse HEAD` with optional
locks and lazy fetch disabled, filesystem monitoring disabled, and transports
disabled. Optional `--checkout-sha SHA` must match that observation. Optional
`--pr-head-sha SHA` is separately labeled `reported_pr_head_sha`; a CI merge
checkout SHA is not presented as the PR head. Synthetic tests label their fixture
metadata explicitly and do not pretend the owned fixture directories are Git
checkouts.

## Timing an existing suite command

The thin mode executes the exact argv following `--`, without importing the
suite or the catalog in the coordinator:

```bash
.venv/bin/python scripts/adhoc/ci_scheduling.py suite \
  --name test_example --attempt-role primary \
  --output-dir .temp/ci-receipts/test-example-primary-001 \
  -- .venv/bin/python scripts/test_example.py
```

Commands run from the helper's derived repository root. Pass the intended Python
executable explicitly; workers do not call `uv` or synchronize environments.
The helper preserves the child exit status (signal exits become `128 + signal`),
retains merged output, and replays that output after the command finishes. This
mode identifies the command by exact argv and its hash and records the helper
hash. It reports command, exit, and wall time; `coverage_verified` remains false.
The existing suite remains responsible for its assertions and skip policy.

Console forwarding requires a complete original-output measurement, including
for an ordinary nonzero child exit. It reads through the regular-file,
non-following, nonblocking integrity guard into a private bounded-memory spool,
checks the recorded byte count and hash, and prints only that verified snapshot.
It never reopens an unverified log pathname for printing. Rejected FIFO or
symlink replacements are retained as failed evidence without opening them for
console output. Readback or forwarding errors preserve any primary failure,
force an unsuccessful report, and are retained in its error before the summary
is written.

A diagnostic attempt must use `--attempt-role diagnostic` and a separate new
destination/name. It cannot overwrite a primary receipt. Callers must retain the
primary exit status as the gate decision; a later diagnostic success does not
repair a failed primary. A thin command receipt never independently establishes
method coverage. The fixed CI aggregate below checks its specific gate and slide
commands alongside detailed Stage 3 and Stage 4 evidence.

## Stage 4

`stage4 --suite plots|bundle` executes the complete dynamically discovered suite
in one fresh child and records every method lifecycle through the same verified
source loader and result recorder as Stage 3. The bundle module still imports
its builder first; the coordinator never imports the test module or products.
`PROTSTRUCT_STAGE4_RENDER_REQUIRED=1` selects required rendering, where every
method must succeed and all skips fail. An absent flag selects optional mode;
other flag values fail.

Before installing the slides extra in the remainder CI job, run:

```bash
.venv/bin/python scripts/adhoc/ci_scheduling.py stage4 \
  --suite plots --absence-probe --output-dir .temp/ci-run/probe-plots
.venv/bin/python scripts/adhoc/ci_scheduling.py stage4 \
  --suite bundle --absence-probe --output-dir .temp/ci-run/probe-bundle
```

Each probe discovers the complete module but runs only the fixed render methods:
three plot methods and one bundle integration method. Every selected method must
skip for observed root-package absence. In that same child, `find_spec` must
return `None`, importing the root must raise `ModuleNotFoundError` naming exactly
`matplotlib`, and no Matplotlib distribution may be installed. Present packages,
broken installations, another missing dependency, fixture skips, and an existing
render-required flag cannot establish absence. The canonical source loads before
this dependency observation, preserving its product import order.

An optional full run permits skips only on these fixed render IDs, with the same
genuine-absence evidence. Its `render_coverage` remains `optional`; it cannot
substitute for required rendering. Probe receipts say `absence-observed`, with
`method_inventory_complete: false` and `full_coverage: false`. Required successful
full runs say `required-complete`, with complete method inventory and no skips.

## Fixed CI remainder and aggregate

The remainder job uses one fresh root with these fixed siblings:

- `probe-plots/` and `probe-bundle/`: benchmark-only absence probes;
- `gate/`: timing and method receipts from the delegated gate;
- `remainder/`: partial completion report and `gate-command/` process evidence;
- `oldslides/`: the separate legacy slide command's primary thin receipt.

After probing absence and installing the locked slides extra, run
`ci-remainder --output-dir ROOT/remainder`. It verifies both probes, then launches
exactly `bash scripts/validate.sh --ci-stage3-delegate`, using absolute producer
paths, required rendering, and `ROOT/gate` for timings.
The command also binds `SLIDES_DIAGNOSTICS_DIR=ROOT/gate-slides-diagnostics`,
retaining the gate's slide diagnostics in the uploaded root even if the gate
fails before the separate legacy slide command. This directory is distinct from
the legacy command's diagnostics. Relocated command verification checks this
third environment override together with rendering and timing settings.
It requires successful
Stage 3 delegation and both complete required Stage 4 receipts, with optional and
required discovery agreeing. It always remains Stage 3 partial. The legacy slide
command may run before or after this wrapper, but must complete before aggregation.
All ordinary gate suites and guards retain their existing gate ownership.

Each fixed-platform workflow uploads artifacts named
`ci1851-PLATFORM-RUNID-ATTEMPT-stage3-A` through `-stage3-D`, plus
`ci1851-PLATFORM-RUNID-ATTEMPT-remainder`. The remainder artifact contains the
whole root above. Upload logs and receipts even after failure. The final job runs
`ci-aggregate --artifacts-root DIR --output-dir NEW --platform-label LABEL`, where
LABEL is `ubuntu-latest` or `macos-latest`; NEW must be outside the artifact input
directory. The reported dependency variables `PROTSTRUCT_CI_REMAINDER_RESULT` and
`PROTSTRUCT_CI_STAGE3_RESULT` must both equal `success`. Missing or failed outcomes
produce an unsuccessful aggregate receipt even when older artifacts exist.

The aggregate selects the highest available producer attempt no newer than its
own attempt for each of these five fixed lanes. It never falls back after that
selected attempt fails validation. This supports GitHub retries carrying earlier
successful jobs while retaining their actual producer attempts. Unknown artifact
names, missing lanes, duplicate/future attempts, and malformed evidence fail.

It independently discovers Stage 3 again, checks every shard's complete discovery
and exact assignment, and requires their disjoint union to equal that discovery.
Requests, startup records, process registration/completion, logs, terminal events,
and summary agreement are rechecked after download. Reconstructed commands use
validated original producer paths, so relocation cannot accidentally change the
command being verified. Every source/helper/checkout/actual-OS identity must match,
as must the reported workflow/run/event and PR head. Nested evidence must match
its lane's producer attempt exactly. Expected job IDs are `stage3`, `remainder`,
and `validate`. These remain reported CI identities, not authentication claims.

The aggregate also requires successful remainder gate execution, honest Stage 3
delegation, the exact three-plus-one absence probes, both required Stage 4 suites,
and the exact successful primary legacy slide command. Only this final CI report
can set `full_coverage: true` for the split gate. The standalone gate remains a
complete independent invocation.

Custody admission is explicit. Producers can collect nested observations with a
live proof of their current custodian; that proof does not establish final group
cleanup. Downloaded-artifact collection defaults to independently owned cleanup.
The remainder verifier first verifies its exact successful primary
`remainder/gate-command` process, including uncancelled completion, source/CI
bindings, log integrity, and independently verified group absence. Only then may
its completed custody proof admit matching delegated Stage 3 discovery and
required Stage 4 receipts. Producer paths are compared as recorded identities,
without dereferencing them after download. Missing, failed, cancelled, pending,
or differently bound owners cannot admit inherited evidence. Stage 3 shard,
absence-probe, and oldslides lanes still require independent ownership.

## Regression controls

`scripts/test_ci_scheduling.py` uses small temporary modules owned by that test.
They traverse the same discovery launcher, execution launcher, result hook, and
collector used by Stage 3. Controls cover independent same-leaf roots, fresh
globals across workers, timestamp-valid stale bytecode, assignment errors,
stale/corrupted child and process evidence, method and
fixture failures, double errors, subtest outcomes, skip distinctions, and false
promotion of partial coverage. POSIX controls launch only owned tiny Python
processes to exercise SIGTERM cleanup, a TERM-ignoring descendant after leader
exit, deferred cancellation during registration, and handler restoration. The
controls use shorter private grace periods and retain honest unresolved outcomes
when zombie/group absence cannot be established. These controls never execute the real Stage 3
suite. Their temporary state is disposable; production run evidence is retained
at the caller's chosen persistent destination.

`scripts/test_ci_nested_ownership.py` exercises a tiny real gate-command tree,
including two TERM-ignoring workers with the production grace period, premature
supervisor exit, an inherited log writer, cancellation during registration, an
unrelated sentinel, and relocated final-custody admission and rejection. These
controls establish explicit owned synthetic invocation boundaries and bound leaf
lifetimes and fallback cleanup. Their application children retain custody. The
existing standalone signal controls retain their independent owned-group tests;
synthetic boundary isolation is not a production custody bypass.
