# Native Reduce and Probe transport, 2026-12-26

This diagnostic launcher retains the operating system's wait for the directly
invoked executable. A failed build leaves its coordinate output on disk and
blocks every subsequent Probe call. The evidence here comes from inert child
processes and synthetic input. [Launcher](../../scripts/reduce_native_capture.py) ·
[Focused tests](../../scripts/test_reduce_native_capture.py)

## Callable contract

The parent supplies a `Request`, an absent absolute destination under an owned
directory, and absolute path and SHA-256 pins for the applicable files.
`Request.record()` describes the ordered native argv, input bindings,
environment and wait bounds without launching a child. The parent freezes
`Request.sha256()` before execution and passes the retained value to
`capture(request, expected_request_sha256=...)`. Use the returned context with
one caller. A successful context exit requires every requested call and a
final recheck of the inputs, executable identities and retained files.

| Route | Callable and input |
| --- | --- |
| Standalone | `standalone_build()` invokes the pinned Reduce image with `-quiet -build -DB` and the retained file operand. Its stdin is empty. |
| PHENIX preparation | Call `run_reduce_with_timeout(stdin_lines, parameters=...)` with `parameters="-quiet -trim -"` for trim. With the default `do_flips=False`, use `parameters="-oh -his -flip -keep -allalt -limit120 -pen9999 -"` for build. The input pin identifies the exact serialized trim stdin. Build stdin follows the vendor line-sequence convention applied to trim stdout. The adapter inserts `-DB <dictionary> -ALLALT` ahead of the caller's options. The native wait survives the dispatcher's discarded integer. The dispatcher exit status is unavailable. |
| PHENIX-style Probe | Supplying a Probe pin to a stock preparation requests primary contacts, printable contacts and the denominator, in order. `fully_buffered(command, stdin_lines=...)` checks the executable and each argument, including selection strings. All three stdin streams must equal the successful build's stdout, including its final newline. |
| Shared H with preparation bypassed | After a stock preparation context exits successfully, `shared_h_source()` returns its build-output and completion-receipt pins. A `shared-h` request takes those pins as `input` and `preparation_receipt`, plus a Probe pin. Pass the completed context object as `preparation=` to the new capture. It rechecks the predecessor's evidence and invokes only the three Probe roles. Separate counters can reuse the same bytes in that parent process. |
| Version | `version()` returns the checked banner bytes, including any line ending. Reduce requires status 2 and one complete banner on stderr. Probe requires status 0 and one complete banner on stdout. The other stream must be empty. |
| Observer | `observe()` uses the standalone quiet-build argv with an independently pinned diagnostic image. Its private working directory starts empty. The launcher supplies a fresh 64-character lowercase hexadecimal `PROTSTRUCT_REDUCE_NONCE`. |

The preparation and Probe adapters replace the transport at the callable
boundary. Their only executable children are the reviewed images named in the
request. Each child starts a fresh session with separate binary stream files.
The owner bounds the native wait and calls the existing EntrySandbox group
cleanup on every leader outcome. Any signal attempt after a reaped leader
records a lingering group and refuses the call, even when cleanup succeeds.
This ownership model assumes reviewed helpers and a live supervisor. A process
that deliberately detaches can escape process-group observation.
[Group cleanup](../../scripts/entry_sandbox.py) ·
[Configured PHENIX reference capture](../../scripts/onesar_t05_phenix_capture.py)

## Reading an attempt

`request.json` at the attempt root contains the parent-pinned plan. Once
input serialization succeeds, the launcher writes `stdin.bin` and the call's
`request.json` in the numbered directory before checking arguments and input binding.
It opens `stdout.bin` and `stderr.bin` immediately before spawning the child.
The call's `result.json` records the outcome at the stage reached. After a
native wait it includes the effective argv, PID and session, leader and final
statuses, timeout, cleanup and stream identities.

For #2157, removing the final LF from the proposed primary, printable or count
input triggered a refusal before either output file opened. Each refused call
retained its request, stdin and result. Its wait had no PID and a null return
code. Neither output path had an expected pin, and `missing_artifacts` was empty.
The attempt's `result.json` lists retained pins in `expected_artifacts_sha256`.
At close, `artifacts_sha256` records the hashes read from those paths.
If a pinned path is absent, the inventory lists it in `missing_artifacts`.
Other read failures appear by path in `artifact_inspection_errors`. Completion
requires the observed hashes to match every expected pin.

The observer writes `work/reduce-events.tsv` on a separate channel. The
launcher passes its bytes, nonce, native return code and dictionary hash to
`decode_trace`. After the child wait, stream checks and successful decoding,
the launcher calls `stat()` on the pinned dictionary path. The call receipt
in `01-build/result.json` retains the hex-encoded pathname, device, inode and
byte count under `launcher_dictionary_stat` even if the comparison fails.
The launcher compares these fields with the observer's dictionary record and
checks the observer's hash against the request pin. The hash checks and the
path lookup occur separately. The observer's open and the launcher's lookup
can reach different files at the same path.
The launcher also checks the decoded PID, nonce, return code, and input and
stdout sizes and hashes. Failed decoding retains the raw trace and refusal.
A fully matched nonzero build retains the diagnosis and stops.
[Decoder](../../scripts/reduce_native_observer.py)

## Hermetic evidence

One standalone fake-child canary ran before the broader tests. On-disk
inspection matched the literal argv and child-reported PID, PGID and SID
(`62285`) to the launch receipt. Native status was 0 and the group was absent
without a signal. The independently hashed 24-byte file operand had SHA-256
`b57a262136cf87c2a63ea7aa984e5ab4df6d9ff3c8bf26c3edc01a703e38d899`.
The 21-byte stdout had SHA-256
`4404bfd6beee9bbb74303c82e108b8720657bdb79d5d9aa1b2eea94288be28a9`.
The initial canary receipt remains in the local worktree at
`.temp/native-reduce-canary-w_nco68l/attempt/`.

The initial 24 tests passed with `.venv/bin/python -B scripts/test_reduce_native_capture.py`.
The registered standalone driver's plan-only regression also passed.
The fixtures use executable Python stand-ins, a test-only file-format check
restricted to fixture bytes, and the real launch and cleanup path. An owned
copy of the native `true` executable exercises the production image check.
The controls cover a masked native status with coordinate output, changed
argv and payloads, missing or exchanged evidence, nonzero Probe with a contact
row, a zero-status dictionary diagnostic, role-specific version status, and
observer nonce and process bindings. TERM-resistant descendants exercise
deadline escalation on both tool boundaries. Separate cases leave a
descendant after a zero or nonzero leader exit.

## Capture review regressions

For #2152, the original missing-stderr fixture refused the next Probe call
but listed the deleted file's cached hash as observed. The regression checks
the missing path, the original pin and the original `FileNotFoundError`.
A replaced stdout records both its descriptor pin and the hash of the
replacement. A replacement after the last verification prevents completion.
A symlink and a FIFO each produce a path-specific inspection error while
the original native build refusal survives. On a successful five-call
fixture, every inventory hash matched the retained bytes.

For #2153, synthetic versions reproduced the empty return for a valid Reduce
banner and acceptance of split and wrong-stream banners for both roles. The
corrected tests check the exact bytes returned for each role and retain both
streams on a banner refusal.

For #2158, the 24MR receipts show `reduce.4.16.250520\n` on stderr with
status 2 and `probe.2.26.021123\n` on stdout with status 0. The opposite
stream is empty in each receipt. The historical recorder used text mode,
which maps LF, CRLF and CR to `\n`. The original terminator bytes are
unknown. The new launcher captures both streams as bytes and returns the
validated banner with its original ending.
[Reduce receipt](../../data/coscientists/openscientist/retained_799_24MR_attempt01/24MR/reduce-version.json) ·
[Probe receipt](../../data/coscientists/openscientist/retained_799_24MR_attempt01/24MR/probe-version.json) ·
[Retained text-mode recorder](../../data/coscientists/openscientist/retained_799_24MR_attempt01/24MR/sources/toolchain.py#L421-L440)

All 26 focused capture tests passed with the existing locked interpreter.

For #2160, a `reduce-error` directory made the original fixture's zero-status
trim fail with `native stderr reports an error`. The fixture now hex-encodes
its JSON metadata and writes diagnostic bytes verbatim. A fresh fake-child
canary at `.temp/native-reduce-canary-reduce-error-h_0941bi/attempt/` exited
0. The decoded argv, working directory and process IDs matched the receipts,
and all seven saved artifact hashes matched the inventory.

For #2161, the synthetic wire trace and the launcher's path lookup agreed on
all four dictionary fields in the successful capture. Replacing the dictionary
with identical bytes between decoding and the lookup produced different inodes
and the original `Refusal` in both the call and attempt receipts. After another
same-byte replacement, decoding each saved trace with its retained nonce, wait
status and dictionary pin reproduced the match and mismatch against the saved
launcher fields.

For #2162, the PHENIX fixture accepted the trim and default build strings
shown above. With `do_flips=True`, it accepted
`parameters="-oh -his -flip -keep -allalt -limit120 -"` for build.
The caller check applies `shlex.split` to the string and requires the planned
tokens in order. Both the list `["-quiet", "-trim", "-"]` and the reordered
string `"-trim -quiet -"` failed before launch. Each call retained the supplied
command, stdin and refusal. Eight focused tests passed with the locked
interpreter. [Focused tests](../../scripts/test_reduce_native_capture.py)

## Strict transport on retained 1SAR inputs

In the committed 1SAR attempt04 stock trim receipt, the native status is 255
and the adapter recorded caller status 0. This transport requires native
status 0 for trim and would stop before build.
[Stock trim receipt](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/01-trim/result.json)

The stock build emitted 241,520 bytes ending in LF. The first 241,519 bytes
have the same SHA-256 as each retained primary, printable and count stdin.
Given that build output, the exact-byte check would refuse each of those
inputs before launching Probe because the final LF is missing.
[Build receipt](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/02-build/result.json) ·
[Primary request](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/03-primary/request.json) ·
[Printable request](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/04-printable/request.json) ·
[Count request](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/05-count/request.json)

## Remaining scientific work

For #876, the instrumented executable still needs a reviewed build-to-source
attestation and matched stock controls for observer effects. The rejected
24MR build's termination cause remains unresolved. For #799, a future
registration and the existing worker, parent, inventory and sidecar checks
govern any restart. For #872 and #873, the intended study caller still needs
an integration review against its selected vendor version and scientific
options. For #790, dictionary and flip controls, component H coverage,
population membership and independent recounts remain open. Benchmark
admission remains outside the scope of this transport review.
[Retained standalone disposition](standalone_dictionary_canary_execution_2026-09-28.md) ·
[Registered driver](../../scripts/bench_dictionary_loaded_reduce.py)
