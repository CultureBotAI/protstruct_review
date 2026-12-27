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
| PHENIX preparation | `run_reduce_with_timeout(stdin_lines, parameters=...)` accepts the trim and build option lists in order. The input pin identifies the exact serialized trim stdin. Build stdin follows the vendor line-sequence convention applied to trim stdout. The adapter inserts `-DB <dictionary> -ALLALT` ahead of the caller's options. The native wait survives the dispatcher's discarded integer. The dispatcher exit status is unavailable. |
| PHENIX-style Probe | Supplying a Probe pin to a stock preparation requests primary contacts, printable contacts and the denominator, in order. `fully_buffered(command, stdin_lines=...)` checks the executable and each argument, including selection strings. All three stdin streams must equal the successful build's stdout, including its final newline. |
| Shared H with preparation bypassed | After a stock preparation context exits successfully, `shared_h_source()` returns its build-output and completion-receipt pins. A `shared-h` request takes those pins as `input` and `preparation_receipt`, plus a Probe pin. Pass the completed context object as `preparation=` to the new capture. It rechecks the predecessor's evidence and invokes only the three Probe roles. Separate counters can reuse the same bytes in that parent process. |
| Version | `version()` uses a separate `reduce-version` or `probe-version` request. It checks the pinned toolchain banner and the role's expected status, 2 for Reduce or 0 for Probe. |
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

`request.json` contains the parent-pinned plan. Each numbered call directory
retains its own request, `stdin.bin`, `stdout.bin`, `stderr.bin` and
`result.json`. The result records the effective argv, PID and session, leader
status before cleanup, final native status, timeout, cleanup signals, verified
group absence and stream identities. A refusal before launch leaves the
native status unavailable. The attempt's `result.json` inventories the
retained evidence by SHA-256.

The observer writes `work/reduce-events.tsv` on a separate channel. The
launcher passes its bytes, nonce, native return code and dictionary hash to
`decode_trace`. It checks the decoded PID, input and stdout sizes and hashes,
and the opened dictionary's path, device, inode, size and hash. Failed decoding
retains the raw trace and refusal. A fully decoded nonzero build also retains
the diagnosis and stops. [Decoder](../../scripts/reduce_native_observer.py)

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

All 24 tests passed with `.venv/bin/python -B scripts/test_reduce_native_capture.py`.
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

## Remaining scientific work

For #876, the instrumented executable still needs a reviewed build-to-source
attestation and matched stock controls for observer effects. The rejected
24MR build's termination cause remains unresolved. For #799, a future
registration and the existing worker, parent, inventory and sidecar checks
govern any restart. For #872 and #873, the intended study caller still needs
an integration review against its selected vendor version and scientific
options. For #790, dictionary and flip controls, component H coverage,
population membership and independent recounts remain open. Transport
completion supplies no benchmark or clinical admission.
[Retained standalone disposition](standalone_dictionary_canary_execution_2026-09-28.md) ·
[Registered driver](../../scripts/bench_dictionary_loaded_reduce.py)
