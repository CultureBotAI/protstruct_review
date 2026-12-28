# One interacting ethanol pair for the Reduce status decision

The paired native control has not run. This preregistration (`reduce-pair28/2`) corrects the unexecuted pair protocol at `bfe01d7` for #2177 and #2178. It tests whether stock and observed Reduce produce identical output and zero waits on a fabricated pair and whether the observer reaches the predicted two-donor clique. The earlier singleton control at `3a0526b` exercised group zero. Its retained receipt is `../observer-evidence/parity28/result.json`. [Singleton result](reduce_parity28_result_2026-12-28.md)

## Input and predictions

The fixture contains only the three heavy atoms of EOH A 1 and EOH A 2. The second copy turns the first by 180° about the oxygen's z axis and translates it 2.800 Å along z. The C–O axes lie in parallel planes. This places the two hydroxyl rotation paths within reach of each other. The six HETATM records and END occupy 478 LF-terminated bytes with SHA-256 `c8c6d9db2894fec523b9995b5a8ff52b92d0b4fae37b45576dd433e9dc30b641`. [Fabricated coordinates](data/reduce_pair28/canary.pdb)

The predictions below follow Reduce revision `d723303c0ae7a9991a4f723b74f9bfa268d33e87` and the observer's event sites. [Observer source map and decoder](../../scripts/reduce_native_observer.py) · [Event fields](../../scripts/adhoc/reduce_native_observer.hpp)

| Stage | Required evidence for this input |
| --- | --- |
| Dictionary | One model. The explicit dictionary contains 39,488 unique residue entries. Its EOH entry has nine CONECT records for three heavy atoms and six hydrogens. The first EOH lookup parses those nine records. The second uses the cached table. Each lookup supplies six hydrogen placement plans (`CTab.cpp` lines 296–309 and 318–439, `reduce.cpp` lines 930–935). |
| Movers | Each hydroxyl oxygen creates a `RotDonor` (`AtomPositions.cpp` lines 269–283). Require two candidates, two eligible movers, empty group zero with local return 0 and one clique. The two-index subset yields EOH A 2 O then EOH A 1 O at search entry (`DisjointSets.cpp` lines 125–161 and 194–224, `AtomPositions.cpp` lines 497–514 and 580–593, `Mover.cpp` lines 245–247). |
| Search | Donor initialization returns true (`Mover.h` lines 124–127, `Rot.cpp` lines 84–96). Both donors have zero orientation penalty and neither flips (`RotDonor.h` line 38, `Rot.h` line 35). This gives one enabled penalty problem. Two vertices have at most one edge. Tree reduction eliminates both before timed enumeration, so the observer must record `network eliminated` and `network_return 0` (`AtomPositions.cpp` lines 885–958, `MoveableNode.cpp` lines 1750–1777 and 2370–2411). |
| Assignments | The decoder binds each choice to its member in search order. Record its low-resolution index, selected high-resolution index (0–19), matching applied index and nondefault flag. Both donors have high-resolution search. Their default predicate always returns false, so even index zero contributes one to the adjustment tally (`RotDonor.h` lines 26–31, `RotDonor.cpp` lines 45–49 and 178–194). |
| Returns | Require two nondefault choices, signed clique return 2, caller fold to status 0 and optimizer return 0 with adjustment tally 2. Require a successful flush, both main return events at 0 and independent zero waits (`AtomPositions.cpp` lines 1211–1238, `reduce.cpp` lines 229–242 and 261, `main.cpp` lines 784–789 and 822–830). |

## One paired attempt

The parent first commits and reviews this registration, then runs the following commands from the M5 observer worktree. The plan reads repository files only. Static preflight verifies the same source, image, dictionary, build receipt, toolchain and SDK pins as the singleton and checks the new fixture and both strict request digests. It reads local Git blobs. The parent records the matching plan digest independently before execution. [M5 artifact pins](data/reduce_parity28/m5.sha256) · [Driver](../../scripts/adhoc/reduce_pair28.py)

```sh
.venv/bin/python -B scripts/adhoc/reduce_pair28.py --plan
.venv/bin/python -B scripts/adhoc/reduce_pair28.py --preflight
.venv/bin/python -B scripts/adhoc/reduce_pair28.py --execute "$REVIEWED_PLAN_SHA256"
```

Execution claims the fresh directory `../observer-evidence/pair28` once. Stock runs first. Both images receive `-quiet -build -DB <same pinned dictionary> <same absolute canary.pdb>`, empty stdin, `LC_ALL=C` and separate private working directories. Only the observer receives the fresh trace nonce. Each wait has a 30-second deadline, one second of TERM grace and a one-second reap bound. Require a reaped leader, verified process-group disappearance and zero signal attempts. The pinned capture checks effective argv, native wait, identities and open stream descriptors. [Capture contract](reduce_native_capture_2026-12-26.md)

Launch the observer only after a successful stock capture, verified completion receipt and exact stock inventory. Any stock failure ends the attempt. A native status of 1 from either image is unexplained for this fixture and refuses the pair. Preserve the available streams, wait and refusal receipts. In the generic search, initialization failure writes `ERROR` to stderr (`AtomPositions.cpp` lines 1249–1255). The projected-time limit applies during enumeration of an irreducible subgraph (`MoveableNode.cpp` lines 2246–2269).

## Interpretation and evidence

Require the full observer decoder through dictionary identity, ordered optimization events, signed return fold, adjustment tally, flushed output, normal return and return after teardown. Bind the trace to the launched PID and nonce, the actual dictionary descriptor, input and stdout identities, and the independent native wait. Compare each role's actual stdout and stderr bytes against the other role after verifying size and SHA-256 against the pinned call receipt. Recovered descriptor bytes remain available for comparison following a pathname replacement. The replacement still refuses the pair. A missing verified stream yields an unknown comparison. [Observer contract](reduce_native_observer_2026-12-26.md)

Qualification requires the complete predicted trace, both waits at 0, equal argument tails and byte-identical stdout and stderr. Any discrepancy or incomplete evidence refuses the pair. Only the observer exposes its internal path.

Retain the plan, driver source, input and observer build receipt. Each attempted capture retains its request, input copy, call request, stdin, stdout, stderr, wait and cleanup records and transport result. Keep the observer TSV and decoded diagnosis when available. Check the complete inventory before launching the observer and again when sealing the files read-only. The parent retains the final receipt digest independently. An interrupted or partial directory consumes the attempt. Any repeat requires a fresh registration.

The two builds used different compilers and SDKs. This control addresses their behavior on this one input. The historical 24MR cause, scientific hydrogen placement, near-limit behavior, Probe scoring and cohort admission remain outside its scope.
