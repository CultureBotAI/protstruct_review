# Native Reduce evidence for #876 and #799

The private observer diagnoses its own single-model `-quiet -build -DB <dictionary> <input>` invocation. The cause of the historical 24MR status 1 remains unresolved. [Stopped canary](standalone_dictionary_canary_execution_2026-09-28.md)

## Build and launcher contract

Set `REDUCE_SOURCE` to a local Reduce Git checkout containing revision `d723303c0ae7a9991a4f723b74f9bfa268d33e87`. From the repository root run

```sh
.venv/bin/python -B scripts/reduce_native_observer.py --source "$REDUCE_SOURCE" --dry-run
.venv/bin/python -B scripts/reduce_native_observer.py --source "$REDUCE_SOURCE" --build reduce-observer-v1
.venv/bin/python -B scripts/test_reduce_native_observer.py
```

Dry-run verifies the pinned recursive tree listing, checks every selected Git blob and applies the line map in memory. The build requires a fresh name under `.temp`, CMake and Clang. Hashing uses CommonCrypto on macOS and requires OpenSSL development files on Linux. The private directory retains modified sources, original license notices, compile and link commands, logs and `build.json`. Its `executable` path is relative to that directory. UCSF developed the underlying libpdb software, with modifications by J. Michael Word at Duke University. The original Reduce notices credit J. Michael Word and ReliaSolve. [Build recipe and decoder](../../scripts/reduce_native_observer.py) · [Original trace writer](../../scripts/adhoc/reduce_native_observer.hpp)

The launcher supplies a fresh private cwd owned by the child user, separate stdout/stderr capture and a unique 64-character lowercase hexadecimal `PROTSTRUCT_REDUCE_NONCE`. The observer exclusively creates `reduce-events.tsv` with mode 0600. Each LF-terminated ASCII row carries the nonce, a one-based sequence number, a site and its fields. Paths and mover descriptors use hex-encoded bytes.

Call `decode_trace(raw, nonce=nonce, returncode=native_wait, dictionary_sha256=pinned_digest)` on the retained bytes. A complete trace yields a JSON-safe dict. Unsupported routes, gaps, faults or contradictions raise `ValueError`. Bind `pid`, `nonce`, `input_bytes`, `input_sha256`, `stdout_bytes`, `stdout_sha256` and the dictionary's `path_hex`, `device`, `inode`, `bytes` and `sha256` to the launcher's independent receipts. Pin the executable and `observer_map_sha256` to a reviewed build.

The 2026-12-26 dry-run and 12 hermetic fixture tests passed. The macOS arm64 compile smoke produced executable SHA-256 `793962bd3420b0ecd254c5ba027236c2cc8d5c0a0b0fcc922aa36f12ddf1aca2`. Static inspection verified the embedded revision and observer map against the build receipt.

## What the native sites establish

| Pinned site | Evidence |
| --- | --- |
| `main.cpp` dictionary selection and `CTab.cpp:318–439` | Explicit path, opened descriptor identity, SHA-256 over the actual `fgets` chunks, clean EOF, byte position, close and unique index count. CONECT parsing is lazy. Parsed, cached and missing lookups and component plan sources remain separate. An alternate dictionary selection invalidates the explicit route. Chemical H coverage remains unassessed. |
| `findCliques`, `orientSingles`, `SearchClique` | Candidate and eligible counts, ordered groups before search, actual members at entry, low/high orientation at each tally and the native default predicate. Group zero holds singletons. An explicitly enumerated empty inventory has its own finding. Bypassed search or an unfinished group prevents diagnosis. |
| `MoveableNode.cpp:2246–2269,2393–2411` and `SearchClique` | Problem order, disabled-state skips, elimination, completed enumeration and the projected remaining CPU-time limit tested during enumeration. Initialization failure identifies the mover. An abandoned secondary flip check is unsupported. |
| `reduce.cpp:229–261` and `main.cpp:822–830` | Signed local returns, each caller fold, adjustment tally, optimizer status, flushed output count/digest, normal source return site, return through local teardown and independent native wait. A completed zero-change clique and a failed clique both produce status 1. `cliques` retains each cause in mixed runs. |

## Outstanding guards

1. Before diagnostic registration, independently attest the executed image to the reviewed source, recipe, effective toolchain, SDK, linked objects and logs. Exercise actual event sites with approved owned controls, including fallback, missing lookups, zero change, both failure exits, skipped search and late output failure. Match stock and observer bytes, stderr and status, and test timing effects near the search limit. Current verification covers synthetic wire fixtures and compilation.
2. Before a 24MR diagnostic, register the retained input digest, effective argv, dictionary, limits, unique request and destination. Verify native PID/group ownership, raw streams, wait, timeouts, cleanup and the complete file inventory. Preserve every failed attempt and stop for review.
3. A separate #799 canary needs authorization, fresh registered input and native build status zero. Require successful worker and parent receipts and component sidecar verification. Clashscore also requires admitted Probe scoring and H, pair and denominator recounts. Flip entries require their registered flip recount. Stop at the first failed entry. Cohort expansion and any PHENIX/shared-H study retain their separate registration and review gates. [Standalone registration](standalone_dictionary_rerun_preregistration_2026-09-28.md)
