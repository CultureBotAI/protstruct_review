# One standalone Reduce observer control for #2150 and #876

Registered before execution. The question is whether the installed stock image and the compiled #2156 observer produce the same native status, PDB bytes and stderr on **one fabricated ethanol residue**, and whether the observer accounts for the expected dictionary lookup and singleton through process exit. The coordinates were written for this control. The only input is a 241-byte, LF-terminated PDB with three heavy atoms, C1, C2 and O. Its SHA-256 is `2e410dccfe4555f7be5a2d0b4e740c974569a74a01e93a5ad47d1cd331b43280`. [Input](data/reduce_parity28/canary.pdb) · [Driver](../../scripts/adhoc/reduce_parity28.py)

## Predictions and decision rule

1. **External behavior.** Predict two zero native waits with identical stdout and identical stderr, including line endings. Use the entire byte streams. Each build must emit coordinates and satisfy the existing transport checks for stderr, stream descriptors, input and image identities. Compare the retained effective arguments after the executable. Both invocations use `-quiet -build -DB <absolute dictionary> <same absolute canary.pdb>`, empty stdin and `LC_ALL=C`. Each starts in a separate empty private working directory. Only the observer receives its fresh trace nonce.
2. **Dictionary and optimization.** Predict one model, 39,488 indexed residues, one parsed EOH lookup, nine EOH CONECT records and one dictionary plan event containing six placement plans. The pinned dictionary supplies these counts. Predict one candidate, one eligible mover, one singleton assignment for atom O of EOH A 1 and zero cliques. The selected orientation and adjustment count are observations. The decoder must reconcile the count to the assignment.
3. **Closure.** Require every event in sequence through the flushed output, normal return site and return after local teardown. Bind the nonce and PID to the observer launch, dictionary descriptor to the launcher stat and pin, input and output byte counts and digests to retained files, and return to the native wait. Require clean process-group disappearance without a signal on each side. The wall limit is 30 seconds per child, with one second of TERM grace and the capture module's one-second reap bound. [Capture contract](reduce_native_capture_2026-12-26.md) · [Decoder](reduce_native_observer_2026-12-26.md)
4. **Stop.** An identity fault, nonzero status, timeout, surviving group, missing or unexpected evidence, byte difference, count discrepancy or incomplete closure stops qualification. A stock refusal ends the attempt before the observer. Record the first attempt, including a negative or interrupted one. Any follow-up needs a new registration.

Retain each attempted launch, any refusal, the available native waits and all stream files. For each child with a recorded PID, verify each output's byte count and SHA-256 against the pinned call receipt for its open descriptor. If the named file was replaced, use the recovered descriptor copy and retain the replacement for inspection. Compare stdout and stderr independently. A stream comparison is `null` when either side lacks verified bytes. A spawn failure gives `null` for that role's status, the argv comparison and both stream comparisons, even if the launcher created empty files. Verified empty output from two launched children compares equal. Agreement on recovered output leaves the identity refusal in force.

## Static build evidence

Both images are arm64 Mach-O. The selected stock source files match Git revision `d723303c0ae7a9991a4f723b74f9bfa268d33e87`. The dictionary at that revision has Git blob `f3fe5898e5a15db4855255cb8ebbe8be7766e59f` and SHA-256 `0da5ec87a909bb0eb8df480c42ce74bef92e710ff939764f960a62b0d9b38ab9`. Static pins were collected with `shasum -a 256`. The SDK and dylib records below come from `otool -l` on the two images. [M5 file pins](data/reduce_parity28/m5.sha256)

| Artifact | Stock | Observer |
| --- | --- | --- |
| Executable SHA-256 | `9d633cc9e2ae539a7f0871fe96a8e4303448a6a5aba8adee03dd0dda63049ff4` | `a8cf8b0bffa4de4d7d44fe0d20bbf458c1cbcf2b82472fe71cca25b0ec4068e2` |
| CMake and recorded C++ compiler | 4.2.3, AppleClang 14.0.3.14030022, empty build type | 4.4.5, AppleClang 21.0.0.21000401, Release with `-O3 -DNDEBUG` |
| Mach-O minimum OS and build SDK | 13.3 and 13.3 | 27.2 and 27.2 |
| Linked libSystem.B / libc++.1 versions | 1319.100.3 / 1500.65.0 | 1359.40.3 / 2200.32.0 |

Preflight rederives the instrumented source from the reviewed Git blobs, checks both on-disk source sets, the observer recipe, map, receipt, compile commands and logs, and verifies each final link's main object and three static archives. It checks the current compiler driver, linker, SDK settings, CommonDigest header and SDK link stubs. The #2156 receipt SHA-256 is `3afad67be095a958a9898d4aba78e4bffcdbe075fbe5277c2d38afe218bc63e9`. These checks identify available artifacts. Historical stock SDK contents, build-time file opens and runtime dyld shared-cache contents remain unattested.

## Parent execution

From the registered observer worktree root, the driver derives the single destination `../observer-evidence/parity28`. The parent directory must exist and the destination must be absent. The default plan and `--plan` read repository files only. They validate the syntax of absolute request paths and serialize the configured spellings without inspecting tool or destination paths. Static preflight checks those paths for symlink components, recomputes both request digests against the plan, and verifies the registered artifacts. It writes nothing and invokes local Git to read the pinned source. For unchanged inputs, `--plan` and a successful `--preflight` report the same plan digest. Retain the reviewed digest in the parent record before execution.

```sh
.venv/bin/python -B scripts/adhoc/reduce_parity28.py --plan
.venv/bin/python -B scripts/adhoc/reduce_parity28.py --preflight
.venv/bin/python -B scripts/adhoc/reduce_parity28.py --execute "$REVIEWED_PLAN_SHA256"
```

Execution claims the destination once, saves the frozen plan, driver source, fixture and build receipt, and runs stock then observer. Each role retains the launch request, input copy, stdin, stdout, stderr and wait/cleanup receipts. The observer also retains the raw TSV and decoded diagnosis when available. The driver checks capture hashes again at close, marks evidence read-only and prints the final receipt digest for independent retention. The owner can change filesystem permissions. A killed supervisor can leave a partial directory, which consumes the attempt.

A qualified pair supports external byte/status agreement and an internally closed, explicit-dictionary singleton trace for these images, settings and input only. Different compiler and SDK builds prevent attributing a discrepancy solely to instrumentation. Clique optimization, nonzero causes, near-limit timing, fallback and scientific hydrogen coverage remain untested. The historical 24MR cause, #799 admission, #790 and Probe scoring remain outside this control.
