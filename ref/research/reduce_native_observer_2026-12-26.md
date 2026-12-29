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

## Penalty order and compile evidence

For #2156, swapping the two complete penalty blocks in the `changed` fixture and renumbering the events reproduced the defect. The earlier decoder accepted a disabled penalty after a solved one. In the pinned `AtomPositions.cpp:898–901,923–948`, each lower threshold admits all states allowed by the preceding threshold. Once every mover has an enabled state, later penalties in that clique cannot reach the disabled branch. The corrected decoder rejects the reordered trace. A control retains an initial disabled penalty and a disabled flip after a solved flip. Each flip resets the states and restricts one mover independently at lines 1060–1084.

Both macOS arm64 smoke builds used the pinned Reduce revision above and tree-list SHA-256 `1fbe4a891270613004d6ee225761be6d2e6366594776cddb09feebdc6a71720f`. Each passed its dry-run. The decoder change is part of the observer map.

| Local build receipt | Observer map SHA-256 | Executable SHA-256 | Hermetic observer tests passed |
| --- | --- | --- | --- |
| 2026-12-26 · `.temp/reduce-native-reviewed-smoke/build.json` | `d5f1af02d423b45ff965b01e79947a830eb91540bc0f2a4a01072d82b68b53d9` | `793962bd3420b0ecd254c5ba027236c2cc8d5c0a0b0fcc922aa36f12ddf1aca2` | 12 |
| 2026-12-27 · `.temp/reduce-native-2156-smoke/build.json` | `641876644820c577d2d34b5542417b006b4425fde5281185a3f0439f55cc1afa` | `a8cf8b0bffa4de4d7d44fe0d20bbf458c1cbcf2b82472fe71cca25b0ec4068e2` | 14 |

The fresh receipt has SHA-256 `3afad67be095a958a9898d4aba78e4bffcdbe075fbe5277c2d38afe218bc63e9`. An independent file hash matched its executable digest. Static string inspection found the full pinned revision and corrected map in the executable. Verification stopped at compilation and static inspection.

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
